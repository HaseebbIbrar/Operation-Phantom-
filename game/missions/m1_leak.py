"""MISSION 1 — THE LEAK: The Missing Information.

Veyra Systems, 14th floor, just after midnight.  The specification for
Project LANTERN (an encryption system Veyra builds for the Sentinel
Directorate) was printed and walked out of the building.

Truth of the night (what the player must reconstruct):
  23:30  Camera 3 taken offline by Dana Cole with a fake maintenance tag
  23:38  Marcus Reed buys coffee across town (so he is NOT in the building)
  23:42  Reed's badge – actually a clone – opens the server room
  23:46  Priya Shah is at the vending machine, away from her desk
  23:47  The LANTERN spec prints from Priya's workstation (WS-12), remotely
         queued with an admin account
  Dana was coerced by a caller using the Directorate code "PHANTOM" and an
  envelope on Directorate stationery delivered the badge-encoder cable.
"""
from game.core.state import Clue, Statement
from game.world.characters import Outfit

NUMBER = 1

INFO = {
    "number": 1,
    "code": "THE LEAK",
    "title": "The Missing Information",
    "location": "VEYRA SYSTEMS  //  14TH FLOOR  //  00:12",
    "briefing": [
        "Agent Wren. Forty minutes ago the full specification for Project LANTERN left Veyra Systems. "
        "LANTERN is the encryption backbone the Directorate commissioned for our field network. If it is "
        "sold, every agent we run is exposed.",
        "Three staff were on the 14th floor tonight. Building security has frozen the floor. Nobody leaves "
        "until you say so.",
        "Find out how the spec left the building and who made it possible. Collect evidence, interview the "
        "staff and look for statements that do not survive contact with the facts.",
        "Report to me on the secure line in the lobby when you have something solid.  — Director A. Hale",
    ],
    "debrief": [
        "Dana Cole disabled camera 3 and gave a stranger admin access to the print queue. She did not act "
        "alone: the orders came from a caller using the Directorate authorisation code PHANTOM, and the "
        "cloning cable arrived in an envelope on Directorate stationery.",
        "Someone inside the Sentinel Directorate is running this leak.",
    ],
    "carry_forward": ["c1_cam_tag", "c1_sticky", "c1_envelope", "c1_badge_log", "c1_print_log",
                      "c1_encoder_cable", "c1_confession"],
    "complete_flag": "m1_reported",
    "level": "office",
}

CLUES = [
    Clue("c1_badge_log", "Server Room Access Log", "digital", 1,
         "Badge #0417 (M. Reed) opened the server room at 23:42.",
         "SECURE DOOR CONTROLLER — SERVER ROOM 14-B\n\n23:05  #0233  D. COLE      GRANTED\n"
         "23:42  #0417  M. REED      GRANTED\n00:15  ALARM  DATA-LOSS-PREVENTION TRIGGERED\n\n"
         "Badge #0417 belongs to Marcus Reed, LANTERN project manager.",
         prop="terminal"),
    Clue("c1_receipt", "Café Receipt", "physical", 1,
         "Nocturne Café, Harbour Street — 23:38, paid with M. Reed's loyalty card.",
         "NOCTURNE CAFÉ — 41 HARBOUR STREET\n1 x Flat White ...... 3.40\nLoyalty member: M. REED\n"
         "Time: 23:38\n\nHarbour Street is a twenty-five minute drive from Veyra Systems.",
         prop="receipt"),
    Clue("c1_print_log", "Print Queue Log", "digital", 1,
         "LANTERN_SPEC_v3.pdf (42 pages) printed at 23:47 from workstation WS-12.",
         "PRINT ROOM MFP-2 — JOB HISTORY\n\n23:47  LANTERN_SPEC_v3.pdf   42 pp   source: WS-12\n"
         "       queued by: admin (remote session)\n\nWS-12 is Priya Shah's workstation.",
         prop="terminal"),
    Clue("c1_vending", "Vending Machine Record", "digital", 1,
         "Priya Shah's staff card used at the break-room machine at 23:46.",
         "BREAK ROOM VENDING — CARD LOG\n\n23:46  STAFF CARD  P. SHAH   Hot chocolate\n\n"
         "The break room is at the far end of the floor from WS-12.",
         prop="terminal"),
    Clue("c1_cam_tag", "Camera 3 Maintenance Tag", "physical", 1,
         "Camera 3 offline 23:30–00:10 'for maintenance', authorised by D. Cole.",
         "MAINTENANCE IN PROGRESS — DO NOT POWER ON\nDevice: CCTV-03 (north corridor)\n"
         "Offline: 23:30 – 00:10\nAuthorised: D. COLE (Systems)\nTicket No.: ________",
         prop="tag",
         hidden_detail="The ticket number is blank. Every genuine Veyra maintenance tag is printed with a "
                       "ticket number by the service desk — this one was filled in by hand.",
         hidden_side="back"),
    Clue("c1_sticky", "Sticky Note", "document", 1,
         "Hand-written: 'THU — LOCKER K — 02:00'.",
         "A yellow note stuck under Dana Cole's keyboard:\n\n    THU — LOCKER K — 02:00\n\n"
         "The handwriting is not Dana's — the letters are blocky, deliberately disguised.",
         prop="sticky",
         revisit_note="Archive Nine stores seized property in evidence lockers lettered A–M. 'Locker K' was "
                      "never a station locker: it is a Directorate evidence locker."),
    Clue("c1_envelope", "Shredded Envelope", "document", 1,
         "Fragments with part of a Sentinel Directorate crest.",
         "Three strips recovered from Dana's waste bin. Reassembled they read:\n\n"
         "   '...ENTINEL DIRECT...'   '...FFICE OF THE D...'\n\nA crest is embossed in the corner.",
         prop="envelope",
         hidden_detail="Printed on the inside flap: stationery batch SD-DO-117.",
         hidden_side="back",
         revisit_note="Batch SD-DO-117 is issued only to the Office of the Director."),
    Clue("c1_encoder_cable", "Badge Encoder Cable", "physical", 1,
         "An RX-9 card-encoder cable hidden behind server rack 4.",
         "USB to card-reader cable, model RX-9. Used to copy access badges.\n\n"
         "Veyra IT never purchased RX-9 hardware. Someone brought it in.",
         prop="cable"),
    Clue("c1_confession", "Dana Cole's Confession", "testimony", 1,
         "Dana was ordered by a caller using the Directorate code 'PHANTOM'.",
         "\"He called my personal phone. He knew about my brother's debts. He used a Directorate "
         "authorisation code — PHANTOM — and said I was helping a national-security operation. "
         "I took camera 3 offline and left an admin session open. The cable came in that envelope.\"",
         prop="phone"),
]

STATEMENTS = [
    Statement("s1_reed_left", "Marcus Reed", "I left the building at 23:15. I was nowhere near the server room.", 1),
    Statement("s1_dana_camera", "Dana Cole", "Camera 3 went down for routine maintenance. It was ticketed, all above board.", 1),
    Statement("s1_priya_print", "Priya Shah", "I never printed anything tonight. I was at my desk the whole time.", 1),
    Statement("s1_dana_alone", "Dana Cole", "Nobody went into the server room after eleven except me.", 1),
]

CONTRADICTIONS = [
    {"id": "k1_reed", "statement": "s1_reed_left", "clues": ["c1_badge_log"],
     "title": "Reed's badge after he 'left'",
     "explain": "Reed says he left at 23:15, but his badge opened the server room at 23:42. Either he is lying — "
                "or someone else was carrying his badge.",
     "set": ["contra_reed"]},
    {"id": "k1_dana", "statement": "s1_dana_camera", "clues": ["c1_cam_tag"],
     "title": "A maintenance tag without a ticket",
     "explain": "Dana claims camera 3 was ticketed maintenance, but her tag has no ticket number. The outage "
                "was arranged by hand — by her.",
     "set": ["contra_dana"]},
    {"id": "k1_priya", "statement": "s1_priya_print", "clues": ["c1_print_log"],
     "title": "Printed from Priya's workstation",
     "explain": "Priya says she printed nothing, yet the LANTERN spec printed from WS-12 at 23:47.",
     "set": ["contra_priya"]},
    {"id": "k1_dana2", "statement": "s1_dana_alone", "clues": ["c1_badge_log"],
     "title": "Someone else entered at 23:42",
     "explain": "Dana insists nobody but her entered after eleven — the door controller logged badge #0417 at 23:42.",
     "set": ["contra_dana_alone"], "optional": True},
]

OBJECTIVES = [
    {"id": "o1_staff", "text": "Interview the night staff",
     "done": {"flags": ["met_dana", "met_reed", "met_priya"]},
     "progress": {"flags": ["met_dana", "met_reed", "met_priya"]}},
    {"id": "o1_evidence", "text": "Search the floor for evidence of the leak",
     "done": {"clues": ["c1_badge_log", "c1_print_log", "c1_cam_tag", "c1_sticky", "c1_envelope"]},
     "progress": {"clues": ["c1_badge_log", "c1_print_log", "c1_cam_tag", "c1_sticky", "c1_envelope"]}},
    {"id": "o1_contra", "text": "Expose contradictions  [TAB] Case File, then Present",
     "after": ["o1_staff", "o1_evidence"],
     "done": {"flags": ["contra_reed", "contra_dana", "contra_priya"]},
     "progress": {"flags": ["contra_reed", "contra_dana", "contra_priya"]}},
    {"id": "o1_alibi", "text": "Check Reed's and Shah's alibis, then question them again",
     "after": "o1_contra",
     "done": {"flags": ["reed_cleared", "priya_cleared"]},
     "progress": {"flags": ["reed_cleared", "priya_cleared"]}},
    {"id": "o1_confront", "text": "Find proof of the badge clone and confront Dana Cole",
     "after": "o1_alibi", "done": {"flags": ["dana_confessed"]}},
    {"id": "o1_report", "text": "Report to Director Hale on the secure line (lobby)",
     "after": "o1_confront", "done": {"flags": ["m1_reported"]}},
]

# ------------------------------------------------------------------ characters
NPCS = {
    "dana": {
        "name": "Dana Cole", "role": "NIGHT SYSTEMS ADMINISTRATOR",
        "outfit": Outfit(jacket=(52, 70, 92), trousers=(34, 38, 48), shirt=(200, 206, 214), skin=(226, 186, 160),
                         hair=(150, 96, 52), hair_style="long", build="female", has_tie=False),
        "start": "intro", "return": "hub",
        "nodes": {
            "intro": {"lines": [
                "You're the Directorate agent? Building security said someone was coming.",
                "I'm Dana Cole. I keep the servers alive on the night shift. I already told security — "
                "I didn't see anything."],
                "set": ["met_dana"], "next": "hub"},
            "hub": {"lines": ["What else do you need? I have racks to babysit."], "choices": [
                {"text": "Walk me through your night.", "next": "night", "once": True},
                {"text": "What happened to camera 3?", "next": "camera", "once": True},
                {"text": "Your camera tag has no ticket number.", "next": "tag_pressed", "once": True,
                 "if": {"flags": ["contra_dana"], "not_flags": ["dana_confessed"]}},
                {"text": "[Confront] Someone cloned Reed's badge. You helped them.", "next": "confront",
                 "if": {"flags": ["contra_dana", "reed_cleared", "priya_cleared"], "clues": ["c1_encoder_cable"],
                        "not_flags": ["dana_confessed"]}},
                {"text": "[Confront] I know this was you.", "next": "confront_weak",
                 "if": {"flags": ["contra_dana", "reed_cleared", "priya_cleared"], "not_flags": ["dana_confessed"]}},
                {"text": "Thank you, Dana.", "next": "after_confession",
                 "if": {"flags": ["dana_confessed"]}},
                {"text": "That's all for now.", "next": None},
            ]},
            "night": {"lines": [
                "Quiet shift. Patching, backups. I badged into the server room around eleven and was in and out all night.",
                "Nobody went into the server room after eleven except me. I'd have noticed."],
                "statement": "s1_dana_alone", "next": "hub"},
            "camera": {"lines": [
                "Camera 3? It went down for routine maintenance. It was ticketed, all above board.",
                "Firmware update. These things happen."],
                "statement": "s1_dana_camera", "next": "hub"},
            "tag_pressed": {"lines": [
                "I... the service desk must have forgotten to print it. It happens.",
                "Look, I'm not the one whose badge was swiped at 23:42, am I?"],
                "next": "hub"},
            "confront_weak": {"lines": [
                "You know? You have a missing ticket number and a hunch.",
                "Reed's badge opened that door. Unless you can show me how someone copied a badge, we're done."],
                "set": ["dana_needs_proof"], "next": "hub"},
            "confront": {"lines": [
                "...",
                "That's an RX-9 encoder cable. Where did you — behind rack four. Of course.",
                "Fine. FINE. He called my personal phone two weeks ago. He knew about my brother's debts.",
                "He used a Directorate authorisation code. PHANTOM. He said I was helping a national-security operation.",
                "All I had to do was take camera 3 down, leave an admin session open on the print server, "
                "and leave Reed's badge data where the cable could read it.",
                "The cable came in an envelope. Real Directorate stationery. I shredded it. I thought I was "
                "helping my own country."],
                "give": ["c1_confession"], "set": ["dana_confessed"], "next": "hub"},
            "after_confession": {"lines": [
                "What happens to me now?",
                "...Tell Director Hale I'll testify. Whatever PHANTOM is, it's inside your house, not mine."],
                "next": None},
        },
    },
    "reed": {
        "name": "Marcus Reed", "role": "LANTERN PROJECT MANAGER",
        "outfit": Outfit(jacket=(44, 48, 60), trousers=(40, 42, 50), shirt=(220, 226, 236), tie=(30, 70, 140),
                         skin=(232, 196, 170), hair=(110, 108, 104), hair_style="short"),
        "start": "intro", "return": "hub",
        "nodes": {
            "intro": {"lines": [
                "Marcus Reed, I run LANTERN. Security dragged me back here at half past midnight.",
                "Three years of work and some idiot walks it out the door. Ask your questions."],
                "set": ["met_reed"], "next": "hub"},
            "hub": {"lines": ["Well?"], "choices": [
                {"text": "Where were you tonight?", "next": "where", "once": True},
                {"text": "Who had access to the LANTERN files?", "next": "access", "once": True},
                {"text": "Your badge opened the server room at 23:42.", "next": "badge",
                 "if": {"flags": ["contra_reed"], "not_flags": ["reed_cleared"]}},
                {"text": "This receipt puts you across town at 23:38.", "next": "cleared",
                 "if": {"flags": ["contra_reed"], "clues": ["c1_receipt"], "not_flags": ["reed_cleared"]}},
                {"text": "That's all.", "next": None},
            ]},
            "where": {"lines": [
                "I left the building at 23:15. I was nowhere near the server room.",
                "I went for a coffee and a walk to clear my head, then home. Then security called."],
                "statement": "s1_reed_left", "next": "hub"},
            "access": {"lines": [
                "The full spec lives on the print server and in my safe. Admins can reach the server — that's Dana at night.",
                "The Directorate liaison team has a read copy too. Don't look at me like that, it was in the contract."],
                "next": "hub"},
            "badge": {"lines": [
                "That's impossible. My badge has been in my coat all night. The coat's on the rack in my office.",
                "Check it if you don't believe me — the receipt from the café should still be in the pocket."],
                "set": ["reed_hint_coat"], "next": "hub"},
            "cleared": {"lines": [
                "Harbour Street. Twenty-five minutes away. Thank you.",
                "So somebody walked in with a copy of my badge. You can copy these things?"],
                "set": ["reed_cleared"], "next": "hub"},
        },
    },
    "priya": {
        "name": "Priya Shah", "role": "NIGHT QA ANALYST",
        "outfit": Outfit(jacket=(110, 40, 56), trousers=(30, 30, 40), shirt=(30, 30, 40), skin=(176, 124, 92),
                         hair=(26, 20, 18), hair_style="bun", build="female", has_tie=False),
        "start": "intro", "return": "hub",
        "nodes": {
            "intro": {"lines": [
                "Hi — sorry, I'm Priya. QA, night shift. Is this about the alarm?",
                "I run the overnight test suites. Honestly most nights nothing happens."],
                "set": ["met_priya"], "next": "hub"},
            "hub": {"lines": ["Anything else I can help with?"], "choices": [
                {"text": "Did you print anything tonight?", "next": "print", "once": True},
                {"text": "Did you notice anything unusual?", "next": "unusual", "once": True},
                {"text": "The spec printed from your workstation at 23:47.", "next": "pressed",
                 "if": {"flags": ["contra_priya"], "not_flags": ["priya_cleared"]}},
                {"text": "The vending log shows you in the break room at 23:46.", "next": "cleared",
                 "if": {"flags": ["contra_priya"], "clues": ["c1_vending"], "not_flags": ["priya_cleared"]}},
                {"text": "Thanks, Priya.", "next": None},
            ]},
            "print": {"lines": [
                "I never printed anything tonight. I was at my desk the whole time.",
                "Test runs don't need paper."],
                "statement": "s1_priya_print", "next": "hub"},
            "unusual": {"lines": [
                "Camera 3's light was off in the north corridor. Dana said it was maintenance.",
                "And Dana's been really jumpy for a couple of weeks. Personal stuff, I think."],
                "next": "hub"},
            "pressed": {"lines": [
                "From WS-12? That's — no. No, I didn't.",
                "Okay. I wasn't at my desk the whole time. I went to the break room. I didn't want it to look like I was slacking.",
                "Check the vending machine, it logs staff cards."],
                "set": ["priya_hint_vending"], "next": "hub"},
            "cleared": {"lines": [
                "23:46. So I was at the other end of the floor when it printed.",
                "Then somebody used my machine remotely. That needs admin rights. Only Dana has those at night."],
                "set": ["priya_cleared"], "next": "hub"},
        },
    },
}

# ------------------------------------------------------------------ Hale on the phone
PHONE = {
    "name": "Director Hale", "role": "SECURE LINE",
    "start": "intro",
    "nodes": {
        "intro": {"lines": ["Wren. What have you got?"], "choices": [
            {"text": "Dana Cole confessed. The order came from inside the Directorate — code PHANTOM.",
             "next": "report", "if": {"flags": ["dana_confessed"]}},
            {"text": "Nothing solid yet.", "next": "not_yet", "if": {"not_flags": ["dana_confessed"]}},
        ]},
        "not_yet": {"lines": ["Then why are you calling me? Get back to work, Agent."], "next": None},
        "report": {"lines": [
            "...PHANTOM. You're certain of that?",
            "Then we have a mole. Say nothing to anyone outside this line.",
            "Report to the Directorate operations wing at 08:00. I'll have the liaison team assembled for you.",
            "Good work, Wren."],
            "set": ["m1_reported"], "next": None},
    },
}
