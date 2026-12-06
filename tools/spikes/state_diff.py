import sys; sys.path.insert(0,'.')
from ursina import *
app = Ursina(size=(320,200), development_mode=False)
application.asset_folder = Path('.').resolve()
from game.world.level_base import Level
from game.world import materials
L = Level()
L.wall((0,0),(4,0)); L.wall((0,2),(4,2))
L.finalize()
sts=[]
for np in L.static.findAllMatches('**/+GeomNode'):
    gn=np.node(); net=np.getNetState()
    for i in range(gn.getNumGeoms()): sts.append(net.compose(gn.getGeomState(i)))
print('geoms', len(sts), 'unique', len(set(sts)))
a,b = sts[0], sts[1]
print(a); print('-----'); print(b)
application.quit()
app.run()
