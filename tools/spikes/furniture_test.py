import sys; sys.path.insert(0,'.')
from ursina import *
from panda3d.core import Filename
app = Ursina(size=(1280,720), development_mode=False)
window.color = color.black
from game.world.level_base import Level
from game.world import assets, materials
from game.world.characters import Humanoid, Outfit
L = Level()
L.floor(-5,-4,5,4,'carpet',uv=.6); L.ceiling(-5,-4,5,4)
L.room(-5,-4,5,4, texture='wall_panel')
items = [('desk',(0,0,1),0),('chairDesk',(0,0,0.3),180),('computerScreen',(0,0.76,1.15),180),('computerKeyboard',(0,0.76,0.85),180),
         ('bookcaseClosedWide',(-3.5,0,3.6),180),('pottedPlant',(4.3,0,3.4),0),('lampSquareFloor',(-4.4,0,-3.4),0),('loungeSofa',(3,0,-3.3),0),('tableCoffee',(3,0,-2.2),0),('trashcan',(1,0,1.5),0),('kitchenCoffeeMachine',(-1.4,0.76,1.2),180)]
for name,pos,rot in items:
    e = assets.furniture(name, position=pos, rotation_y=rot, parent=L.static)
    print(name, 'loaded' if e else 'MISSING', assets.furniture_size(name))
L.lights.ambient((.14,.16,.24))
L.lights.directional((1,-2,1.3),(.4,.48,.7),1.0,bounds=(-5,5,-4,4))
L.lights.spot((0,3,0.6),(0,0.7,1),(1,.85,.6),2.6,fov=60)
L.lights.point((3,2.4,-2.6),(1,.7,.4),1.2,radius=5)
L.finalize()
h = Humanoid(Outfit(jacket=(60,66,80)), position=(1.2,0,0.2), rotation_y=200)
camera.position=(2.8,2.3,-3.6); camera.fov=75; camera.look_at(Vec3(0,0.6,1))
n=[0]
def update():
    n[0]+=1; h.animate(1/60,0)
    if n[0]==20: base.win.saveScreenshot(Filename('docs/screenshots/_tmp/furniture.png')); application.quit()
app.run()
