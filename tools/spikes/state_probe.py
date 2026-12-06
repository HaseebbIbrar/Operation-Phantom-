import sys; sys.path.insert(0,'.')
from ursina import *
app = Ursina(size=(320,200), development_mode=False)
application.asset_folder = Path('.').resolve()
from game.world.levels.office import OfficeLevel
L = OfficeLevel(); L.build(); L.finalize()
from collections import Counter
c = Counter(); attrs = Counter()
for np in L.static.findAllMatches('**/+GeomNode'):
    gn = np.node()
    net = np.getNetState()
    for i in range(gn.getNumGeoms()):
        st = net.compose(gn.getGeomState(i))
        c[st] += 1
        for k in range(st.getNumAttribs() if hasattr(st,'getNumAttribs') else 0): pass
print('geomnodes', L.static.findAllMatches('**/+GeomNode').getNumPaths(), 'unique states', len(c))
# what differs: sample a few states
from panda3d.core import ColorScaleAttrib, ColorAttrib, TextureAttrib, ShaderAttrib
cs = Counter(); col = Counter()
for st in c:
    a = st.getAttrib(ColorScaleAttrib); cs[str(a.getScale()) if a else None]+=1
    b = st.getAttrib(ColorAttrib); col[str(b.getColorType()) if b else None]+=1
print('distinct colorscales', len(cs), 'colorattr types', col)
print(L.static.findAllMatches('**/+GeomNode')[0].getParent(), [n.getName() for n in L.static.getChildren()][:5], len(L.static.getChildren()))
application.quit()
app.run()
