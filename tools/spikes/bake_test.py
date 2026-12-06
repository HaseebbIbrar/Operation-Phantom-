import sys; sys.path.insert(0,'.')
from ursina import *
from panda3d.core import Filename, ShaderAttrib
app = Ursina(size=(640,360), development_mode=False)
from game.world.level_base import Level
L = Level()
L.lights.ambient((0.2,0.2,0.25))
a = L.make('cube', (-1,0,0), col=color.black, emission=(.1,.5,.9), static=True)
b = L.make('cube', (1,0,0), col=color.black, emission=(.1,.5,.9), static=False)
print('attrib before', a.getAttrib(ShaderAttrib))
print('input', a.getShaderInput('emission'))
if 'bake' in sys.argv: L.finalize()
camera.position=(0,0,-6)
n=[0]
def update():
    n[0]+=1
    if n[0]==10: base.win.saveScreenshot(Filename('docs/screenshots/_tmp/bake.png')); application.quit()
app.run()
