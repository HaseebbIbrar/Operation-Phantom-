import sys; sys.path.insert(0,'.')
from ursina import *
import time as _t
app = Ursina(size=(1280,720), development_mode=False, vsync=False)
application.asset_folder = Path('.').resolve()
from game.world import stations
from game.world.levels.office import OfficeLevel
from game.world.characters import Humanoid
from game.missions import MISSIONS
mode = sys.argv[1]
L = OfficeLevel(); L.build(); L.finalize()
if mode != 'static':
    for cid, spot in {**L.clue_spots, **L.stations}.items(): stations.build(L, spot)
if mode == 'all':
    for nid, ((x,z),yaw) in L.npc_spots.items(): Humanoid(MISSIONS[1].NPCS[nid]['outfit'], position=(x,0,z))
print('entities', len(scene.entities))
print('static geoms', sum(n.node().getNumGeoms() for n in L.static.findAllMatches('**/+GeomNode')))
print('all geoms', sum(n.node().getNumGeoms() for n in render.findAllMatches('**/+GeomNode')))
camera.position=(-1,2.2,-8.5); camera.look_at(Vec3(3,0.8,-3)); camera.fov=75
n=[0]; t=[0]; upd=[0.0]
def update():
    n[0]+=1
    if n[0]==30: t[0]=_t.time()
    if n[0]==150: print(mode,'fps', round(120/(_t.time()-t[0]),1)); application.quit()
app.run()
