"""Mission 3 level — Archive Nine, the Directorate's restricted records facility, 23:40.

Plan (x right, z up the page), 26 m x 18 m:

    z= 9 +------------+---------------------+-------------+
         | RECORDS    | CENTRAL HALL        | DIRECTOR'S  |
         | VAULT      | locker bank (K)     | CARREL      |
         | (Calder)   |                     | (Hale's)    |
    z= 1 +---door-----+   case table        +---door------+
         | CHECKPOINT |                     | REVIEW ROOM |
         | (Haddad,   |   stacks            | review wall |
         |  spawn)    |                     | registry    |
    z=-9 +------------+---------------------+-------------+
        x=-13        -4                     5            13

Underground and windowless: bare concrete, cold caged work lights and pools
of warm lamp light over the places that matter (case table, locker K,
the Director's desk).  Deliberately the darkest of the three levels.
"""
from ursina import Vec3

from game.world.level_base import Level, rgb
from game.world import props, materials
from game.world.props import _kenney


class ArchiveLevel(Level):
    name = "archive"
    fog = (0.02, 0.025, 0.035, 0.45, 10, 34)

    def build(self):
        self.bounds = (-13, 13, -9, 9)

        # ------------------------------------------------ floors & ceilings
        self.floor(-13, -9, -4, 1, "floor_tiles", uv=0.5, spec=0.35)     # checkpoint
        self.floor(-13, 1, -4, 9, "concrete", uv=0.4, spec=0.2)          # records vault
        self.floor(-4, -9, 5, 9, "concrete", uv=0.4, spec=0.25)          # central hall
        self.floor(5, -9, 13, 1, "floor_tiles", uv=0.5, spec=0.35)       # review room
        self.floor(5, 1, 13, 9, "carpet_red", uv=0.6)                    # Director's carrel
        self.ceiling(-13, -9, 13, 9, texture="concrete", uv=0.3)

        # ------------------------------------------------ walls
        for a, b in [((-13, -9), (13, -9)), ((-13, 9), (13, 9)), ((-13, -9), (-13, 9)), ((13, -9), (13, 9))]:
            self.wall(a, b, texture="concrete", uv=0.4)
        self.wall((-4, -9), (-4, 9), gaps=[(5.5, 7.5, 2.4), (13.0, 15.0, 2.4)], texture="concrete", uv=0.4)
        self.wall((5, -9), (5, 9), gaps=[(5.0, 7.0, 2.4), (12.0, 14.0, 2.4)], texture="concrete", uv=0.4)
        self.wall((-13, 1), (-4, 1), gaps=[(6.0, 7.4, 2.3)], texture="concrete", uv=0.4)
        self.wall((5, 1), (13, 1), gaps=[(4.0, 5.4, 2.3)], texture="wall_panel")

        # ------------------------------------------------ checkpoint (spawn, Haddad)
        props.reception_desk(self, (-7.5, 0, -3.6), 3.0)
        props.glass_partition(self, (-13, -1.4), (-10.4, -1.4))
        _kenney(self, "benchCushion", (-12.4, 0, -6.2), -90, collide=(0.5, 0.5, 1.3))
        props.lockers(self, (-8.0, 0, -8.7), 5, 0)
        props.plant(self, (-4.6, 0, -8.4), "plantSmall2")
        props.wall_screen(self, (-7.5, 2.05, 0.88), 0, size=(2.0, 0.8), seed=61, accent=(255, 176, 64))
        props.ceiling_light(self, (-8.5, 3.17, -5.5), (1.4, 0.35))
        props.ceiling_light(self, (-8.5, 3.17, -2.0), (1.4, 0.35))

        # ------------------------------------------------ records vault (Calder)
        for i in range(4):
            props.bookcase(self, (-12.2 + i * 1.9, 0, 8.6), 0)          # north wall
        for i in range(3):
            props.bookcase(self, (-11.6 + i * 1.9, 0, 5.2), 0)          # free-standing stack row,
            props.bookcase(self, (-11.6 + i * 1.9, 0, 5.7), 180)        # back to back
        props.filing_cabinet(self, (-12.5, 0, 2.0), -90)
        props.filing_cabinet(self, (-12.5, 0, 2.7), -90)
        props.desk(self, (-11.3, 0, 3.6), 90, monitor=False, chair=False)   # sorting table
        _kenney(self, "cardboardBoxClosed", (-4.8, 0, 8.3), 15, collide=(0.5, 0.5, 0.5))
        _kenney(self, "cardboardBoxOpen", (-5.3, 0, 7.4), -10)
        _kenney(self, "cardboardBoxClosed", (-4.7, 0, 2.0), -30, collide=(0.5, 0.5, 0.5))
        props.ceiling_light(self, (-8.5, 3.17, 3.2), (1.4, 0.3), warm=True)

        # ------------------------------------------------ central hall
        props.lockers(self, (1.5, 0, 8.7), 8, 0)                           # evidence locker bank
        for z in (-7.6, -5.7):
            props.bookcase(self, (-3.6, 0, z), -90)                         # stacks, west side
            props.bookcase(self, (4.6, 0, z), 90)                         # stacks, east side
        for x, z in ((-2.2, 4.0), (3.2, 4.0), (-2.2, -6.0), (3.2, -6.0)):
            self.block((x, 1.6, z), (0.5, 3.2, 0.5), texture=materials.get("concrete"), uv=0.4)   # pillars
        props.filing_cabinet(self, (-3.6, 0, 7.6), 90)
        props.filing_cabinet(self, (4.6, 0, 7.6), -90)
        for x, z in ((0.5, 6.0), (0.5, 0.0), (0.5, -6.0)):
            props.ceiling_light(self, (x, 3.17, z), (2.0, 0.3))

        # ------------------------------------------------ review room
        props.desk(self, (7.0, 0, -7.4), 0, monitor=False)                 # facilities desk (stationery log)
        props.filing_cabinet(self, (12.5, 0, -7.8), -90)
        props.filing_cabinet(self, (12.5, 0, -7.1), -90)
        props.server_rack(self, (12.4, 0, -3.0), -90)
        props.wall_screen(self, (5.12, 1.8, -6.5), 90, size=(1.4, 0.8), seed=63)
        props.ceiling_light(self, (9, 3.17, -4), (1.4, 0.35))

        # ------------------------------------------------ Director's carrel
        props.desk(self, (9.0, 0, 7.6), 0, screen_seed=19)                 # Hale's archive desk
        props.desk(self, (12.2, 0, 4.0), -90, monitor=False, chair=False)  # side table
        props.bookcase(self, (6.2, 0, 8.6), 0)
        props.floor_lamp(self, (10.6, 0, 8.4))
        props.plant(self, (5.6, 0, 1.6), "plantSmall1")
        props.ceiling_light(self, (9, 3.17, 5.0), (1.2, 0.3), warm=True)

        # ------------------------------------------------ lights (6 + inspector)
        L = self.lights
        L.ambient((0.34, 0.38, 0.48), 0.5)
        L.directional((0.3, -0.85, 0.4), (0.62, 0.72, 0.95), 0.35, bounds=self.bounds)      # cold fill
        L.point((-8.5, 2.7, -4.0), (0.85, 0.92, 1.0), 1.5, radius=9)                          # checkpoint
        L.flicker(L.point((-8.5, 2.7, 4.6), (1.0, 0.82, 0.6), 1.5, radius=8), speed=9, depth=0.3, seed=4)  # vault
        L.spot((0.5, 3.0, -1.8), (0.5, 0.8, -3.0), (1.0, 0.86, 0.66), 2.6, fov=70, radius=9)  # case table
        L.spot((1.5, 3.0, 6.2), (2.25, 1.2, 8.7), (0.8, 0.9, 1.0), 2.2, fov=70, radius=9)      # locker bank
        L.point((9.0, 2.7, -4.0), (0.75, 0.88, 1.0), 1.4, radius=9)                           # review room
        L.spot((9.0, 3.0, 6.0), (9.0, 0.8, 7.4), (1.0, 0.8, 0.55), 2.4, fov=80, radius=9)      # carrel

        # ------------------------------------------------ gameplay placements
        self.spawn_position = Vec3(-11.0, 0, -7.6)
        self.spawn_yaw = 40
        self.npc_spots = {
            "haddad": ((-7.5, -2.5), 180),
            "calder": ((-8.6, 3.2), 160),
            "hale": ((0.6, 6.9), 180),
        }
        self.clue_spots = {
            "c3_audit_denied": dict(builder="small", kind="document", pos=(-11.3, 0.775, 3.4), rot=80,
                                    name="Calder's Audit File", verb="Read", height=0.05),
            "c3_locker_k": dict(builder="locker", pos=(2.25, 0, 8.7), rot=0, letter="K",
                                name="Evidence Locker K", verb="Open", height=1.2),
            "c3_auth_registry": dict(builder="desk_terminal", pos=(9.5, 0, -4.2), rot=180, seed=21,
                                     name="Key Registry Console", verb="Query", height=1.0),
            "c3_stationery": dict(builder="small", kind="document", pos=(7.2, 0.775, -7.45), rot=-6,
                                  name="Stationery Issue Log", verb="Read", height=0.05),
            "c3_buyer_mail": dict(builder="small", kind="terminal", pos=(9.5, 0.775, 7.4), rot=12,
                                  name="Director's Tablet", verb="Check", height=0.05),
            "c3_calendar": dict(builder="small", kind="document", pos=(8.3, 0.775, 7.45), rot=-15,
                                name="Pocket Diary Page", verb="Read", height=0.05),
            "c3_assignment_memo": dict(builder="small", kind="folder", pos=(12.2, 0.775, 4.0), rot=95,
                                       name="Director's Folder", verb="Read", height=0.05),
        }
        self.stations = {
            "review": dict(builder="wall_terminal", pos=(8.0, 0, 0.85), rot=0, name="Archive Review Terminal",
                           verb="Cross-reference", height=1.45),
            "case_table": dict(builder="case_table", pos=(0.5, 0, -3.0), rot=0, name="Case Table",
                               verb="Final deduction", height=1.0),
        }
