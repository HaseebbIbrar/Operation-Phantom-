import sys; sys.path.insert(0,'.')
from ursina import *
from panda3d.core import Filename
app = Ursina(size=(960,540), development_mode=False)
window.color = color.rgb(.05,.07,.1)
from game.world.level_base import Level
from game.world.characters import Humanoid, Outfit
from game.core.player import PLAYER_OUTFIT
L = Level(); L.floor(-4,-4,4,4,'floor_tiles',uv=.5)
L.lights.ambient((.18,.2,.28)); L.lights.directional((1,-1.5,1.5),(.7,.75,.9),1.0,bounds=(-4,4,-4,4))
L.lights.spot((0,3.5,-1.5),(0,1,0),(1,.85,.6),2.2,fov=60)
L.finalize()
a = Humanoid(PLAYER_OUTFIT, position=(-1.2,0,0), rotation_y=200)
b = Humanoid(Outfit(jacket=(110,32,44), build='female', hair_style='bun', hair=(70,40,22), has_tie=False, skin=(160,110,80)), position=(0,0,0), rotation_y=180)
c = Humanoid(Outfit(jacket=(60,66,80), hair_style='bald', skin=(110,76,56)), position=(1.2,0,0), rotation_y=150)
camera.position=(0,1.3,-4.2); camera.look_at(Vec3(0,1,0))
n=[0]
def update():
    n[0]+=1
    a.animate(1/60, 1.0); b.animate(1/60, 0); b.talk_amount=1; c.animate(1/60, 0); c.look_yaw=-40
    if n[0]==50: base.win.saveScreenshot(Filename('docs/screenshots/_tmp/chars.png')); application.quit()
app.run()
