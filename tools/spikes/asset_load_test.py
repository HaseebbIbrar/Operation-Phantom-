import sys; sys.path.insert(0,'.')
from ursina import *
app = Ursina(size=(320,200), development_mode=False)
src = sys.argv[1]
from panda3d.core import Filename
for name in ('desk','chairDesk','computerScreen','bookcaseClosedWide'):
    try:
        m = loader.loadModel(Filename.fromOsSpecific(f'{src}/furniture/x/Models/{name}.obj'))
        b = m.getTightBounds(); print('OK', name, [round(v,2) for v in b[0]], [round(v,2) for v in b[1]], m.findAllMatches('**/+GeomNode').getNumPaths())
    except Exception as e: print('FAIL', name, e)
import zipfile, os
for f in ('ambience/Final_Captains_Log.mp3',):
    s = loader.loadSfx(Filename.fromOsSpecific(f'{src}/{f}')); print('audio', f, type(s).__name__, round(s.length(),1))
z=zipfile.ZipFile(f'{src}/sounds/kenney_interfaceSounds.zip'); z.extract([n for n in z.namelist() if n.endswith('click_001.ogg')][0], f'{src}/sounds/x')
import glob; p=glob.glob(f'{src}/sounds/x/**/click_001.ogg', recursive=True)[0]
s = loader.loadSfx(Filename.fromOsSpecific(p)); print('audio ogg', round(s.length(),2))
application.quit()
app.run()
