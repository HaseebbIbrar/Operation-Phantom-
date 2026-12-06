"""Mission registry: all three missions' data, indexed by number."""
from game.missions import m1_leak, m2_mole, m3_phantom

MISSIONS = {1: m1_leak, 2: m2_mole, 3: m3_phantom}

CLUES = {c.id: c for m in MISSIONS.values() for c in m.CLUES}
STATEMENTS = {s.id: s for m in MISSIONS.values() for s in m.STATEMENTS}
