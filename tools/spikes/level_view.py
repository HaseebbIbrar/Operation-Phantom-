"""Render a level from several viewpoints: python tools/spikes/level_view.py office"""
import sys, importlib; sys.path.insert(0, '.')
from ursina import *
from panda3d.core import Filename
import os
app = Ursina(size=(1280, 720), development_mode=False, vsync=False, window_type=os.environ.get('PHANTOM_WINDOW', 'onscreen'))
application.asset_folder = Path('.').resolve()
window.color = color.black
from game.world import stations
from game.world.characters import Humanoid
name = sys.argv[1]
mod = importlib.import_module(f'game.world.levels.{name}')
cls = [v for k, v in vars(mod).items() if k.endswith('Level') and k != 'Level'][0]
L = cls(); L.build(); L.finalize()
for cid, spot in {**L.clue_spots, **L.stations}.items(): stations.build(L, spot)
from game.missions import MISSIONS
npcdefs = {}
for m in MISSIONS.values(): npcdefs.update(m.NPCS)
for nid, ((x, z), yaw) in L.npc_spots.items():
    Humanoid(npcdefs[nid]['outfit'], position=(x, 0, z), rotation_y=yaw)
views = [tuple(map(float, v.split(','))) for v in sys.argv[2:]]
import time as _t
n = [0]; t0 = [0]; idx = [0]
camera.fov = 75
def update():
    L.update(time.dt)
    n[0] += 1
    if n[0] == 30: t0[0] = _t.time()
    if n[0] == 150: print('fps', round(120 / (_t.time() - t0[0]), 1))
    if n[0] >= 150 and n[0] % 10 == 0:
        if idx[0] < len(views):
            x, y, z, tx, ty, tz = views[idx[0]]
            camera.position = (x, y, z); camera.rotation = (0, 0, 0); camera.lookAt(Vec3(tx, ty, tz), Vec3(0, 1, 0))
        if idx[0] > 0:
            base.win.saveScreenshot(Filename(f'docs/screenshots/_tmp/{name}_{idx[0]-1}.png'))
        idx[0] += 1
        if idx[0] > len(views): application.quit()
app.run()
