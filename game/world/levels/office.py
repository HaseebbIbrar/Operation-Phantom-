"""Mission 1 level — Veyra Systems, 14th floor, night.

Plan (x right, z up the page), 28 m x 18 m:

    z= 9 +-----------+----------------------+-----------+
         | SERVER    |  NORTH CORRIDOR      | MANAGER'S |
         | ROOM      |  (Dana's desk, cam 3) | OFFICE    |
    z= 3 |           +----door----door------+  (Reed)   |
    z= 1 +---door?   |                      +-----------+
    z= 0 +-----------+    OPEN-PLAN OFFICE  | PRINT &   |
         |  LOBBY    |   (Priya at WS-12)   | BREAK ROOM|
         | (spawn,   |                      |           |
         |  phone)   |                      |           |
    z=-9 +-----------+----windows-----------+-----------+
        x=-14       -6                      6          14
"""
from ursina import Vec3, color

from game.world.level_base import Level, rgb
from game.world import props, stations
from game.world.props import _kenney


class OfficeLevel(Level):
    name = "office"
    fog = (0.03, 0.04, 0.07, 0.35, 14, 40)

    def build(self):
        self.bounds = (-14, 14, -9, 9)

        # ------------------------------------------------ floors & ceilings
        self.floor(-14, -9, -6, 0, "marble", uv=0.35, spec=0.6)          # lobby
        self.floor(-14, 0, -6, 9, "floor_tiles", uv=0.5, spec=0.4)       # server room
        self.floor(-6, -9, 6, 9, "carpet", uv=0.6)                       # office + corridor
        self.floor(6, 1, 14, 9, "carpet_red", uv=0.6)                    # manager
        self.floor(6, -9, 14, 1, "floor_tiles", uv=0.5, spec=0.4)        # print/break
        self.ceiling(-14, -9, 14, 9)

        # ------------------------------------------------ walls
        # outer shell; south wall has a long window band over the open office
        self.wall((-14, -9), (14, -9), gaps=[(9.0, 19.0, 2.6, 0.9)], texture="wall_panel")
        self.wall((-14, 9), (14, 9), texture="wall_panel")
        self.wall((-14, -9), (-14, 9), texture="wall_panel")
        self.wall((14, -9), (14, 9), gaps=[(2.0, 6.0, 2.6, 0.9)], texture="wall_panel")
        props.window_strip(self, -5, 5, -9, facing="south")
        self.window_view((14.35, 1.75, -5), 4, 1.7, facing="east")

        # lobby | open office (door at z -6.0..-4.4) ; server room | corridor (door z 5..6.4)
        self.wall((-6, -9), (-6, 9), gaps=[(3.0, 4.6, 2.3), (14.0, 15.4, 2.3)])
        # lobby | server room (no door)
        self.wall((-14, 0), (-6, 0))
        # open office | north corridor (wide opening x -1..1.6)
        self.wall((-6, 3), (6, 3), gaps=[(5.0, 7.6, 2.5)])
        # open office | print room (door z -5..-3.6) ; corridor | manager (door z 5..6.4)
        self.wall((6, -9), (6, 9), gaps=[(4.0, 5.4, 2.3), (14.0, 15.4, 2.3)])
        # manager | print room
        self.wall((6, 1), (14, 1))

        # ------------------------------------------------ lobby
        props.reception_desk(self, (-10, 0, -5.5), 3.2)
        props.sofa(self, (-12.4, 0, -1.2), 0)
        props.coffee_table(self, (-12.4, 0, -2.4))
        props.plant(self, (-13.4, 0, -8.4))
        props.plant(self, (-6.7, 0, -0.6), "plantSmall2")
        props.elevator(self, (-14 + 0.09, 0, -6.5), -90)
        props.elevator(self, (-14 + 0.09, 0, -3.7), -90)
        props.wall_screen(self, (-10, 2.0, -0.12), 0, seed=21)
        for z in (-6.5, -3):
            props.ceiling_light(self, (-10, 3.17, z), (1.6, 0.4), warm=True)

        # ------------------------------------------------ server room
        for i in range(4):
            props.server_rack(self, (-13.2, 0, 1.4 + i * 1.3), -90)
        for i in range(3):
            props.server_rack(self, (-9.6, 0, 1.6 + i * 1.3), 90)
        props.server_rack(self, (-9.6, 0, 7.8), 90)
        props.ceiling_light(self, (-10, 3.17, 3), (0.3, 3.0))
        props.ceiling_light(self, (-10, 3.17, 7), (0.3, 1.5))

        # ------------------------------------------------ open office (6 desks + WS-12)
        seeds = iter(range(1, 20))
        for x in (-3.6, 0.4):
            for z in (-6.6, -3.2):
                props.desk(self, (x, 0, z), 0, screen_seed=next(seeds))
        props.desk(self, (3.9, 0, -3.2), 0, screen_seed=7)
        props.desk(self, (3.9, 0, -6.6), 0, screen_seed=12)        # WS-12 (Priya)
        props.bookcase(self, (-4.8, 0, 2.5), 0)
        props.bookcase(self, (4.7, 0, 2.5), 0, wide=False)
        props.plant(self, (5.4, 0, -8.4))
        props.whiteboard(self, (-5.9, 1.6, -1.5), -90)
        for x in (-3, 1.5):
            for z in (-6.5, -2.5, 1):
                props.ceiling_light(self, (x, 3.17, z), (1.4, 0.35))

        # ------------------------------------------------ north corridor
        props.desk(self, (-3.5, 0, 7.9), 0, screen_seed=3)          # Dana's desk
        props.filing_cabinet(self, (-5.4, 0, 8.4))
        props.plant(self, (5.3, 0, 8.4), "plantSmall3")
        props.wall_screen(self, (2.5, 1.8, 8.9), 0, seed=8, accent=(255, 90, 90))
        props.ceiling_light(self, (0, 3.17, 6), (4, 0.3))

        # ------------------------------------------------ manager's office
        props.desk(self, (10, 0, 6.8), 180, screen_seed=9)
        props.bookcase(self, (12.6, 0, 1.5), 180)
        props.sofa(self, (8.0, 0, 2.0), 180)
        props.floor_lamp(self, (13.4, 0, 8.4))
        _kenney(self, "rugRectangle", (10, 0.005, 4.5), 0)
        props.ceiling_light(self, (10, 3.17, 5), (1.2, 1.2), warm=True)

        # ------------------------------------------------ print & break room
        _kenney(self, "kitchenBar", (12.7, 0, -1.3), 90, collide=(1.0, 0.6, 1.0))
        _kenney(self, "kitchenCoffeeMachine", (12.7, 0.95, -1.3), 90)
        _kenney(self, "table", (10.4, 0, -4.5), 0, collide=(1.2, 1.2, 0.8))
        _kenney(self, "chair", (10.4, 0, -5.4), 180)
        _kenney(self, "chair", (10.4, 0, -3.6), 0)
        props.filing_cabinet(self, (7.0, 0, -8.4))
        props.ceiling_light(self, (10, 3.17, -4), (1.2, 0.35))
        props.ceiling_light(self, (10, 3.17, -7), (1.2, 0.35))

        # ------------------------------------------------ lights (max 7 + inspector)
        L = self.lights
        L.ambient((0.32, 0.36, 0.48), 0.55)
        L.directional((0.5, -1.0, 0.9), (0.55, 0.65, 0.95), 0.55, bounds=self.bounds)     # moonlight
        L.spot((-10, 3.0, -4.5), (-10, 0, -5.5), (1.0, 0.82, 0.6), 2.2, fov=80, radius=9)  # lobby warm
        L.flicker(L.point((-11.3, 2.6, 4.5), (0.25, 0.7, 1.0), 1.6, radius=9), speed=7, depth=0.3)  # server
        L.spot((3.9, 3.0, -6.0), (3.9, 0.7, -6.6), (1.0, 0.9, 0.7), 2.4, fov=60, radius=7)  # WS-12 lamp
        L.point((0, 2.7, 6.0), (1.0, 0.25, 0.2), 1.0, radius=8)                             # corridor alarm
        L.spot((10, 3.0, 5.5), (10, 0, 6), (1.0, 0.78, 0.5), 2.2, fov=75, radius=9)         # manager
        L.flicker(L.point((10, 2.8, -5), (0.8, 0.95, 1.0), 1.3, radius=8), speed=17, depth=0.5, seed=3)  # print room

        # ------------------------------------------------ gameplay placements
        self.spawn_position = Vec3(-11.5, 0, -7.6)
        self.spawn_yaw = 60
        self.npc_spots = {
            "dana": ((-7.8, 5.6), 270),
            "reed": ((9.2, 4.6), 200),
            "priya": ((3.0, -5.4), 200),
        }
        self.clue_spots = {
            "c1_badge_log": dict(builder="wall_terminal", pos=(-6.15, 0, 3.9), rot=90, name="Server Room Door Controller",
                                 verb="Check", height=1.45),
            "c1_encoder_cable": dict(builder="small", kind="cable", pos=(-12.5, 0.02, 2.05), rot=30,
                                     name="Something behind rack 4", verb="Examine", height=0.05),
            "c1_cam_tag": dict(builder="camera_mast", pos=(-0.5, 0, 8.85), rot=0, name="Camera 3", verb="Examine",
                               height=1.75),
            "c1_sticky": dict(builder="small", kind="sticky", pos=(-3.15, 0.775, 7.74), rot=10,
                              name="Dana's Keyboard", verb="Examine", height=0.05),
            "c1_envelope": dict(builder="bin", pos=(-2.4, 0, 8.5), rot=0, name="Waste Bin", verb="Search", height=0.45),
            "c1_receipt": dict(builder="coat_rack", pos=(13.2, 0, 8.3), rot=180, name="Reed's Coat", verb="Search",
                               height=1.2),
            "c1_print_log": dict(builder="printer", pos=(12.9, 0, -7.9), rot=180, name="Print Room MFP-2",
                                 verb="Check", height=1.0),
            "c1_vending": dict(builder="vending", pos=(8.0, 0, -8.4), rot=180, name="Vending Machine", verb="Check",
                               height=1.2),
        }
        self.stations = {
            "phone": dict(builder="phone", pos=(-8.7, 0, -5.5), rot=0, name="Secure Phone", verb="Call Director Hale",
                          height=1.15),
        }
