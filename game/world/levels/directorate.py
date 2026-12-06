"""Mission 2 level — Sentinel Directorate, operations wing, 08:10.

Plan (x right, z up the page), 26 m x 18 m:

    z= 9 +-------------+----------------+-------------+
         | RECORDS     | BRIEFING ROOM  | FIELD OFFICE|
         | (Okafor)    | evidence board | (Brandt)    |
         |             | secure terminal| lockers     |
    z= 2 +---door------+---door---------+---door------+
         |             CORRIDOR                        |
    z=-1 +---door------+-------- wide opening --------+
         | ATRIUM      |  ANALYST BULLPEN (Voss)       |
         | security    |  desk V-14                    |
         | desk, spawn |                               |
    z=-9 +-------------+---------windows---------------+
        x=-13         -3                              13

Morning: low warm sun through the south windows, cool office lighting
inside – deliberately brighter and colder than Veyra's night-time floor.
"""
from ursina import Vec3, color

from game.world.level_base import Level, rgb
from game.world import props, materials
from game.world.props import _kenney


class DirectorateLevel(Level):
    name = "directorate"
    fog = (0.06, 0.07, 0.09, 0.18, 16, 42)

    def build(self):
        self.bounds = (-13, 13, -9, 9)

        # ------------------------------------------------ floors & ceilings
        self.floor(-13, -9, -3, -1, "marble", uv=0.35, spec=0.6)          # atrium
        self.floor(-3, -9, 13, -1, "carpet", uv=0.6)                      # bullpen
        self.floor(-13, -1, 13, 2, "floor_tiles", uv=0.5, spec=0.4)       # corridor
        self.floor(-13, 2, -4, 9, "carpet", uv=0.6)                       # records
        self.floor(-4, 2, 5, 9, "carpet_red", uv=0.6)                     # briefing room
        self.floor(5, 2, 13, 9, "floor_tiles", uv=0.5, spec=0.4)          # field office
        self.ceiling(-13, -9, 13, 9)

        # ------------------------------------------------ walls
        self.wall((-13, -9), (13, -9), gaps=[(12.0, 24.0, 2.6, 0.9), (3.0, 7.0, 2.6, 0.9)], texture="wall_panel")
        self.wall((-13, 9), (13, 9), texture="wall_panel")
        self.wall((-13, -9), (-13, 9), texture="wall_panel")
        self.wall((13, -9), (13, 9), gaps=[(12.0, 17.0, 2.6, 0.9)], texture="wall_panel")
        props.window_strip(self, -1, 11, -9, facing="south")
        props.window_strip(self, -10, -6, -9, facing="south")
        self.window_view((13.35, 1.75, 5.5), 5, 1.7, facing="east")

        self.wall((-13, -1), (13, -1), gaps=[(4.6, 6.2, 2.3), (15.0, 18.0, 2.5)])   # corridor south side
        self.wall((-3, -9), (-3, -1), gaps=[(3.0, 4.6, 2.3)])                     # atrium | bullpen
        self.wall((-13, 2), (13, 2), gaps=[(4.6, 6.0, 2.3), (13.0, 15.2, 2.3), (21.0, 22.4, 2.3)])
        self.wall((-4, 2), (-4, 9))
        self.wall((5, 2), (5, 9))

        # ------------------------------------------------ atrium (spawn)
        props.reception_desk(self, (-8.0, 0, -5.4), 3.4)
        props.sofa(self, (-11.8, 0, -2.2), 0)
        props.coffee_table(self, (-11.8, 0, -3.4))
        props.plant(self, (-12.4, 0, -8.4))
        props.plant(self, (-3.7, 0, -8.4), "plantSmall2")
        props.elevator(self, (-13 + 0.09, 0, -5.5), -90)
        props.wall_screen(self, (-8.0, 2.05, -1.12), 0, size=(2.2, 0.9), seed=31, accent=(255, 176, 64))
        props.ceiling_light(self, (-8, 3.17, -5), (1.6, 0.4))
        props.ceiling_light(self, (-8, 3.17, -2.5), (1.6, 0.4))

        # ------------------------------------------------ analyst bullpen
        seeds = iter(range(40, 60))
        for x in (0.0, 4.0, 8.0):
            for z in (-7.0, -4.0):
                if (x, z) == (4.0, -4.0):
                    continue
                props.desk(self, (x, 0, z), 0, screen_seed=next(seeds))
        props.desk(self, (4.0, 0, -4.0), 0, screen_seed=7)            # V-14, Elena Voss
        props.desk(self, (11.4, 0, -4.0), 90, screen_seed=next(seeds))
        props.filing_cabinet(self, (12.4, 0, -1.8), 90)
        props.filing_cabinet(self, (-2.4, 0, -1.6), -90)
        props.plant(self, (12.3, 0, -8.4))
        props.whiteboard(self, (-2.9, 1.6, -6.5), -90)
        for x in (1.5, 6.5, 10.5):
            for z in (-6.5, -3.0):
                props.ceiling_light(self, (x, 3.17, z), (1.4, 0.35))

        # ------------------------------------------------ corridor
        props.plant(self, (-12.4, 0, 1.4), "plantSmall3")
        props.plant(self, (12.4, 0, 1.4))
        _kenney(self, "benchCushion", (3.0, 0, 1.55), 0, collide=(1.3, 0.5, 0.5))
        props.wall_screen(self, (8.5, 1.8, 1.88), 0, size=(1.4, 0.8), seed=33)
        for x in (-8, 0, 8):
            props.ceiling_light(self, (x, 3.17, 0.5), (2.4, 0.3))

        # ------------------------------------------------ records office (Okafor)
        for i in range(4):
            props.bookcase(self, (-12.2 + i * 1.9, 0, 8.6), 0)
        props.filing_cabinet(self, (-12.5, 0, 3.0), -90)
        props.filing_cabinet(self, (-12.5, 0, 3.7), -90)
        props.filing_cabinet(self, (-12.5, 0, 4.4), -90)
        props.desk(self, (-8.5, 0, 5.6), 0, screen_seed=11)            # Okafor
        props.desk(self, (-11.2, 0, 6.6), 90, monitor=False, chair=False)   # facilities ledger table
        _kenney(self, "cardboardBoxClosed", (-5.0, 0, 8.4), 10, collide=(0.5, 0.5, 0.5))
        _kenney(self, "cardboardBoxOpen", (-5.1, 0, 7.6), -20)
        props.ceiling_light(self, (-8.5, 3.17, 5.5), (1.4, 0.35), warm=True)

        # ------------------------------------------------ briefing room
        _kenney(self, "table", (0.5, 0, 5.0), 0, collide=(2.0, 0.8, 1.2), scale=0.28)
        for dx in (-0.6, 0.6):
            _kenney(self, "chair", (0.5 + dx, 0, 3.9), 180)
            _kenney(self, "chair", (0.5 + dx, 0, 6.1), 0)
        props.wall_screen(self, (-3.88, 1.8, 5.2), -90, size=(1.8, 1.0), seed=35, accent=(255, 92, 92))
        props.plant(self, (4.4, 0, 8.4), "plantSmall1")
        props.ceiling_light(self, (0.5, 3.17, 5.0), (1.6, 0.4))

        # ------------------------------------------------ field office (Brandt)
        props.lockers(self, (12.6, 0, 5.4), 6, 90)
        props.desk(self, (8.6, 0, 7.6), 0, screen_seed=13)             # Brandt
        self.block((6.4, 0.22, 5.0), (0.45, 0.44, 1.6), texture=materials.get("dark_metal"), rounded=0.04)   # bench
        self.block((6.4, 0.6, 5.3), (0.36, 0.32, 0.6), col=rgb(40, 52, 44), texture=materials.get("fabric"), rounded=0.1,
                   collide=False)                                     # gym bag
        props.plant(self, (5.6, 0, 8.4), "plantSmall2")
        props.ceiling_light(self, (9, 3.17, 5.5), (1.4, 0.35))

        # ------------------------------------------------ lights (7 + inspector)
        L = self.lights
        L.ambient((0.42, 0.45, 0.52), 0.62)
        L.directional((0.45, -0.75, 0.6), (1.0, 0.86, 0.68), 0.6, bounds=self.bounds)       # low morning sun
        L.spot((-8, 3.0, -4.2), (-8, 0, -5.4), (1.0, 0.9, 0.75), 2.0, fov=80, radius=9)       # security desk
        L.point((5, 2.8, -5), (0.85, 0.92, 1.0), 1.6, radius=12)                              # bullpen
        L.point((0, 2.7, 0.5), (0.8, 0.9, 1.0), 1.0, radius=11)                               # corridor
        L.spot((-8.5, 3.0, 4.8), (-8.5, 0.6, 5.6), (1.0, 0.82, 0.6), 2.0, fov=75, radius=9)    # records
        L.spot((0.5, 3.0, 6.2), (0.5, 1.4, 8.9), (1.0, 0.95, 0.85), 2.4, fov=70, radius=9)     # evidence board
        L.flicker(L.point((9, 2.7, 5.5), (0.75, 0.9, 1.0), 1.3, radius=9), speed=11, depth=0.35, seed=2)  # field

        # ------------------------------------------------ gameplay placements
        self.spawn_position = Vec3(-10.5, 0, -7.3)
        self.spawn_yaw = 50
        self.npc_spots = {
            "voss": ((2.6, -2.6), 160),
            "brandt": ((8.2, 4.6), 250),
            "okafor": ((-6.8, 4.2), 200),
        }
        self.clue_spots = {
            "c2_visitor_log": dict(builder="small", kind="folder", pos=(-7.2, 1.1, -5.45), rot=-10,
                                   name="Vehicle Sign-out Log", verb="Read", height=0.05),
            "c2_encoder": dict(builder="small", kind="device", pos=(4.45, 0.775, -4.15), rot=25,
                               name="Desk V-14 Drawer", verb="Search", height=0.05),
            "c2_voss_email": dict(builder="small", kind="terminal", pos=(3.55, 0.775, -4.2), rot=-15,
                                  name="Voss's Tablet", verb="Check", height=0.05),
            "c2_voss_transfer": dict(builder="printer", pos=(12.3, 0, -8.35), rot=180, name="Bullpen Printer",
                                     verb="Check", height=1.0),
            "c2_procurement": dict(builder="small", kind="document", pos=(-8.1, 0.775, 5.45), rot=8,
                                   name="Okafor's In-Tray", verb="Read", height=0.05),
            "c2_access_ledger": dict(builder="small", kind="folder", pos=(-11.2, 0.775, 6.3), rot=80,
                                     name="Facilities Ledger", verb="Read", height=0.05),
            "c2_okafor_memo": dict(builder="bin", pos=(-7.3, 0, 6.6), name="Okafor's Waste Basket", verb="Search",
                                   height=0.45),
            "c2_debt": dict(builder="small", kind="document", pos=(8.95, 0.775, 7.45), rot=-12,
                            name="Brandt's Desk", verb="Search", height=0.05),
            "c2_courier_slip": dict(builder="bin", pos=(10.0, 0, 8.4), name="Brandt's Shredder Tray",
                                    verb="Search", height=0.45),
            "c2_locker_tag": dict(builder="small", kind="keytag", pos=(6.4, 0.78, 5.3), rot=40,
                                  name="Brandt's Gym Bag", verb="Search", height=0.05),
        }
        self.stations = {
            "board": dict(builder="board", pos=(0.5, 0, 8.9), rot=0, name="Evidence Board", verb="Open",
                          height=1.5),
            "terminal": dict(builder="wall_terminal", pos=(4.85, 0, 3.2), rot=90, name="Secure Terminal",
                             verb="Contact Director Hale", height=1.45),
        }
