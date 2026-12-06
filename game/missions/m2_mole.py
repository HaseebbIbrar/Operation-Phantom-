"""MISSION 2 — THE MOLE: The Double Agent.

Sentinel Directorate operations wing.  Three people on the LANTERN liaison
team could have used the PHANTOM code.  The evidence has been arranged to
point at Elena Voss; the real courier is field officer Tom Brandt, who planted
the encoder in Voss's drawer.  Brandt in turn insists PHANTOM's orders came
in a format only the Director's office can issue – the hook for Mission 3.
"""
from game.core.state import Clue, Statement
from game.world.characters import Outfit

NUMBER = 2

INFO = {
    "number": 2,
    "code": "THE MOLE",
    "title": "The Double Agent",
    "location": "SENTINEL DIRECTORATE  //  OPERATIONS WING  //  08:10",
    "briefing": [
        "The PHANTOM code is a Directorate authorisation. Whoever used it works here.",
        "Three people on the LANTERN liaison team could have reached Dana Cole: cryptanalyst Elena Voss, "
        "field officer Tom Brandt and records lead Samuel Okafor.",
        "Search the operations wing, question all three and build the case on the evidence board in the "
        "briefing room. Every accusation needs a motive, the means and the opportunity.",
        "One more thing. Someone in this building will expect you to find the easy answer. Don't.",
    ],
    "debrief": [
        "Tom Brandt was the courier: debts gave him a motive, his expense card bought the RX-9 encoder and the "
        "vehicle log puts him at Harbour Street on Thursday night. He planted the encoder in Elena Voss's desk.",
        "But Brandt never knew who PHANTOM was. The orders reached him in a format only the Director's office "
        "can issue. Director Hale has closed the case. Deputy Director Calder has not.",
    ],
    "carry_forward": ["c2_encoder", "c2_procurement", "c2_courier_slip", "c2_locker_tag", "c2_brandt_testimony"],
    "complete_flag": "m2_reported",
    "level": "directorate",
}

CLUES = [
    Clue("c2_visitor_log", "Vehicle Sign-out Log", "document", 2,
         "Thursday 01:10 — T. Brandt took pool car 7 to 'Harbour district'.",
         "MOTOR POOL — SIGN-OUT REGISTER\n\nThu 01:10  CAR 7   T. BRANDT   Dest: Harbour district   Ret: 03:05\n"
         "Thu 07:45  CAR 2   E. VOSS     Dest: Airport (conference)        Ret: Mon",
         prop="folder"),
    Clue("c2_encoder", "RX-9 Card Encoder", "physical", 2,
         "A badge-cloning encoder found in Elena Voss's desk drawer.",
         "A compact RX-9 card encoder, the device the cable in Veyra's server room plugs into.\n"
         "Found in the top drawer of desk V-14 (Elena Voss). The drawer lock shows fresh scratches.",
         prop="device",
         hidden_detail="Engraved underneath: SERIAL RX9-55120.",
         hidden_side="back"),
    Clue("c2_procurement", "Procurement Record", "document", 2,
         "RX-9 serial 55120 was bought on T. Brandt's expense card.",
         "DIRECTORATE PROCUREMENT — EXPENSE LINE ITEM\n\nItem: RX-9 card encoder (field kit)\nSerial: RX9-55120\n"
         "Card holder: T. BRANDT\nJustification: 'operational requirement' — no operation referenced.",
         prop="document"),
    Clue("c2_debt", "Final Debt Notice", "document", 2,
         "A final demand for £48,000 addressed to Tom Brandt.",
         "FINAL NOTICE — HARCOURT LENDING\nTo: Mr T. Brandt\nOutstanding: £48,200\n"
         "Failure to settle within 14 days will result in legal action.",
         prop="document"),
    Clue("c2_locker_tag", "Locker K Key Tag", "physical", 2,
         "A red key tag stamped 'K' in Brandt's gym bag.",
         "A red evidence-locker key tag stamped K, with a Directorate inventory number.\n"
         "Found in the side pocket of Tom Brandt's gym bag.",
         prop="keytag",
         revisit_note="The inventory number belongs to the Archive Nine evidence locker bank. Only senior staff "
                      "can sign out Archive Nine keys."),
    Clue("c2_access_ledger", "Drawer Access Ledger", "document", 2,
         "Desk V-14's drawer lock was reset on Wednesday — requested by T. Brandt.",
         "ACCESS CONTROL — LOCK RESETS\n\nWed 18:20  Desk V-14 drawer  Requested by: T. BRANDT  "
         "Reason: 'colleague locked out'\nApproved: S. OKAFOR (auto-approved, after hours)",
         prop="folder"),
    Clue("c2_voss_email", "Voss's Travel Confirmation", "digital", 2,
         "Elena Voss was at a Vienna conference from Thursday morning to Monday.",
         "FROM: travel@directorate\nTO: E. VOSS\nConfirmed: VIE conference, depart Thu 09:30, return Mon 18:00.\n"
         "Badge records show no Voss entries Thursday to Sunday.",
         prop="terminal"),
    Clue("c2_voss_transfer", "Voss's Transfer Request", "document", 2,
         "Voss asked to leave the LANTERN team, citing 'concerns about leadership'.",
         "REQUEST FOR TRANSFER — E. VOSS\n\"I no longer have confidence in how LANTERN is being managed at "
         "Director level. I request reassignment.\"\nStatus: DENIED — A. Hale",
         prop="document"),
    Clue("c2_okafor_memo", "Promotion Decision", "document", 2,
         "Okafor was passed over for promotion last month.",
         "HR — PROMOTION BOARD OUTCOME\nCandidate: S. OKAFOR — Head of Records\nOutcome: NOT SELECTED\n"
         "Note: 'Decision by the Director's office.'",
         prop="document"),
    Clue("c2_courier_slip", "Encrypted Courier Slip", "document", 2,
         "A torn courier instruction signed 'PHANTOM' in Brandt's shredder tray.",
         "COURIER INSTRUCTION — EYES ONLY\nCollect package from Veyra (Thu). Deposit: LOCKER K.\n"
         "Do not open. Do not contact.  — PHANTOM\n\nAuthorisation block format: DIR-xx",
         prop="document",
         revisit_note="'DIR-xx' authorisation blocks are generated only by terminals in the Office of the Director."),
    Clue("c2_brandt_testimony", "Brandt's Testimony", "testimony", 2,
         "Brandt was PHANTOM's courier but never met PHANTOM.",
         "\"I picked up a folder from Veyra and put it in locker K. That's all. The orders came with DIR "
         "authorisation blocks — that's the Director's office. I thought it was sanctioned.\"",
         prop="phone"),
]

STATEMENTS = [
    Statement("s2_brandt_inside", "Tom Brandt", "I haven't left the building after hours in weeks.", 2),
    Statement("s2_voss_never", "Elena Voss", "I've never seen that encoder before in my life.", 2),
    Statement("s2_okafor_resets", "Samuel Okafor", "Every lock reset goes through me. I'd remember an odd one.", 2),
    Statement("s2_voss_hale", "Elena Voss", "I told the Director's office LANTERN was being mishandled. Nobody listened.", 2),
]

SUSPECTS = [
    {"id": "voss", "name": "Elena Voss", "role": "Cryptanalyst"},
    {"id": "brandt", "name": "Tom Brandt", "role": "Field Officer"},
    {"id": "okafor", "name": "Samuel Okafor", "role": "Records Lead"},
]

BOARD = {
    "culprit": "brandt",
    "links": {
        "c2_debt": [["brandt", "motive"]],
        "c2_procurement": [["brandt", "means"]],
        "c2_encoder": [["voss", "means"], ["brandt", "means"]],
        "c2_visitor_log": [["brandt", "opportunity"]],
        "c2_locker_tag": [["brandt", "opportunity"]],
        "c2_access_ledger": [["brandt", "opportunity"]],
        "c2_voss_transfer": [["voss", "motive"]],
        "c2_okafor_memo": [["okafor", "motive"]],
        # c1_encoder_cable from Mission 1 also proves means for whoever owns the encoder
        "c1_encoder_cable": [["brandt", "means"], ["voss", "means"]],
    },
    "feedback": {
        "voss": "Elena Voss was in Vienna from Thursday morning — nothing places her at Harbour Street, and the "
                "drawer that held the encoder was opened at someone else's request.",
        "okafor": "Okafor has a grievance, but nothing gives him the means or puts him near Veyra or locker K.",
    },
}

OBJECTIVES = [
    {"id": "o2_suspects", "text": "Question the three suspects",
     "done": {"flags": ["met_voss", "met_brandt", "met_okafor"]},
     "progress": {"flags": ["met_voss", "met_brandt", "met_okafor"]}},
    {"id": "o2_search", "text": "Search the operations wing for evidence",
     "done": {"clues": ["c2_encoder", "c2_procurement", "c2_debt", "c2_visitor_log", "c2_locker_tag",
                        "c2_voss_email"]},
     "progress": {"clues": ["c2_encoder", "c2_procurement", "c2_debt", "c2_visitor_log", "c2_locker_tag",
                            "c2_voss_email"]}},
    {"id": "o2_board", "text": "Build the case on the evidence board and name the mole",
     "after": ["o2_suspects", "o2_search"], "done": {"flags": ["mole_named"]}},
    {"id": "o2_confront", "text": "Interrogate Tom Brandt — find out who gave the orders",
     "after": "o2_board", "done": {"flags": ["brandt_confessed"]}},
    {"id": "o2_report", "text": "Report to Director Hale from the secure terminal",
     "after": "o2_confront", "done": {"flags": ["m2_reported"]}},
]

NPCS = {
    "voss": {
        "name": "Elena Voss", "role": "CRYPTANALYST",
        "outfit": Outfit(jacket=(60, 64, 72), trousers=(36, 38, 44), shirt=(210, 216, 226), skin=(236, 204, 180),
                         hair=(30, 26, 26), hair_style="bun", build="female", has_tie=False),
        "start": "intro", "return": "hub",
        "nodes": {
            "intro": {"lines": [
                "Elena Voss. I flew back from Vienna this morning to find my desk taped off.",
                "Let me guess. Something was found in my drawer."],
                "set": ["met_voss"], "next": "hub"},
            "hub": {"lines": ["Ask what you need to ask."], "choices": [
                {"text": "An RX-9 encoder was in your desk.", "next": "encoder", "once": True,
                 "if": {"clues": ["c2_encoder"]}},
                {"text": "Why did you ask to leave LANTERN?", "next": "transfer", "once": True,
                 "if": {"clues": ["c2_voss_transfer"]}},
                {"text": "Where were you on Thursday night?", "next": "thursday", "once": True},
                {"text": "That's all.", "next": None},
            ]},
            "encoder": {"lines": [
                "I've never seen that encoder before in my life.",
                "And my drawer lock 'failed' on Wednesday. I was told maintenance reset it while I was out."],
                "statement": "s2_voss_never", "next": "hub"},
            "transfer": {"lines": [
                "Because LANTERN's key escrow was being run out of the Director's office with no oversight.",
                "I told the Director's office LANTERN was being mishandled. Nobody listened. My transfer was denied by Hale personally."],
                "statement": "s2_voss_hale", "next": "hub"},
            "thursday": {"lines": [
                "In a hotel in Vienna, presenting a paper to forty cryptographers. Check the travel office."],
                "next": "hub"},
        },
    },
    "brandt": {
        "name": "Tom Brandt", "role": "FIELD OFFICER",
        "outfit": Outfit(jacket=(70, 60, 48), trousers=(40, 40, 44), shirt=(40, 46, 56), skin=(210, 160, 130),
                         hair=(60, 44, 30), hair_style="short", has_tie=False),
        "start": "intro", "return": "hub",
        "nodes": {
            "intro": {"lines": [
                "Brandt. Field. You're the one who cracked the Veyra thing? Nice work.",
                "If you're looking for a leak, start with the analysts. Desk people get bored."],
                "set": ["met_brandt"], "next": "hub"},
            "hub": {"lines": ["Make it quick, I'm due in the field."], "choices": [
                {"text": "Where were you on Thursday night?", "next": "thursday", "once": True},
                {"text": "What do you think of Elena Voss?", "next": "voss", "once": True},
                {"text": "[Interrogate] You bought the encoder and planted it.", "next": "confront",
                 "if": {"flags": ["mole_named"], "not_flags": ["brandt_confessed"], "clues": ["c2_courier_slip"]}},
                {"text": "[Interrogate] You're the mole, Brandt.", "next": "confront_weak",
                 "if": {"flags": ["mole_named"], "not_flags": ["brandt_confessed"]}},
                {"text": "That's all.", "next": None},
            ]},
            "thursday": {"lines": [
                "Here. Paperwork. I haven't left the building after hours in weeks.",
                "Ask anyone."],
                "statement": "s2_brandt_inside", "next": "hub"},
            "voss": {"lines": [
                "Smart. Angry. Wanted off the project. You do the maths."],
                "next": "hub"},
            "confront_weak": {"lines": [
                "The board says so? Boards don't hold up in a hearing.",
                "You've got my debts and a car log. You don't know who I work for, and you never will."],
                "set": ["brandt_needs_slip"], "next": "hub"},
            "confront": {"lines": [
                "...That slip was supposed to be shredded.",
                "Fine. I owe the wrong people forty-eight grand. Someone offered to make it disappear.",
                "I bought the RX-9, I picked up a folder from Veyra on Thursday and put it in locker K. I reset Voss's drawer and left the encoder there.",
                "But I never met PHANTOM. Orders came by courier slip, with DIR authorisation blocks.",
                "DIR blocks come from one place. The Director's office. I thought the job was sanctioned. Maybe it was."],
                "give": ["c2_brandt_testimony"], "set": ["brandt_confessed"], "next": None},
        },
    },
    "okafor": {
        "name": "Samuel Okafor", "role": "RECORDS & ACCESS LEAD",
        "outfit": Outfit(jacket=(40, 44, 52), trousers=(36, 38, 44), shirt=(190, 210, 230), tie=(120, 90, 30),
                         skin=(110, 76, 56), hair=(20, 18, 18), hair_style="bald"),
        "start": "intro", "return": "hub",
        "nodes": {
            "intro": {"lines": [
                "Samuel Okafor, records and access control. If it opens, closes or gets filed, it's mine.",
                "I'll help however I can. This place has been strange for months."],
                "set": ["met_okafor"], "next": "hub"},
            "hub": {"lines": ["What do you need?"], "choices": [
                {"text": "Who can reset a desk lock?", "next": "resets", "once": True},
                {"text": "You were passed over for promotion.", "next": "promotion", "once": True,
                 "if": {"clues": ["c2_okafor_memo"]}},
                {"text": "Your ledger shows Brandt asked to reset Voss's drawer.", "next": "ledger",
                 "if": {"clues": ["c2_access_ledger"]}, "once": True},
                {"text": "That's all.", "next": None},
            ]},
            "resets": {"lines": [
                "Every lock reset goes through me. I'd remember an odd one.",
                "Well — after hours they auto-approve. I review them in the morning. Usually."],
                "statement": "s2_okafor_resets", "next": "hub"},
            "promotion": {"lines": [
                "I was. The Director's office decided. I'm bitter, not stupid.",
                "If I wanted to hurt this place I'd lose a file, not hand LANTERN to a buyer."],
                "next": "hub"},
            "ledger": {"lines": [
                "Brandt? He said a colleague was locked out. It auto-approved — I never looked twice.",
                "Voss was in Vienna by then. Why would he open her drawer while she was away?"],
                "set": ["okafor_ledger_explained"], "next": "hub"},
        },
    },
}

TERMINAL = {
    "name": "Director Hale", "role": "SECURE TERMINAL",
    "start": "intro",
    "nodes": {
        "intro": {"lines": ["Wren. Tell me you have the mole."], "choices": [
            {"text": "Tom Brandt was the courier. He says the orders carried DIR authorisation blocks.",
             "next": "report", "if": {"flags": ["brandt_confessed"]}},
            {"text": "Not yet.", "next": "not_yet", "if": {"not_flags": ["brandt_confessed"]}},
        ]},
        "not_yet": {"lines": ["Then keep looking. The liaison team won't sit still for long."], "next": None},
        "report": {"lines": [
            "Brandt. A debtor grasping at excuses.",
            "DIR blocks can be forged by anyone with a template, Wren. I'm closing the case. Brandt and Voss will both be suspended.",
            "Write it up. You're done."],
            "set": ["m2_reported"], "next": "calder"},
        "calder": {"speaker": "Deputy Director Calder", "lines": [
            "[ENCRYPTED MESSAGE — DEPUTY DIRECTOR I. CALDER]",
            "Wren, he's closing it because of where it leads. The DIR blocks weren't forged — I checked the key logs.",
            "Meet me at Archive Nine tonight. Tell no one. Bring everything you have."],
            "next": None},
    },
}
