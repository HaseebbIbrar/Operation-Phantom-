"""Stage 0 spike: does agency_shader render directional+shadow, spot and point lights?"""
import sys; sys.path.insert(0, '.')
from ursina import *
from panda3d.core import Filename
app = Ursina(size=(1280,720), development_mode=False)
from game.world.agency_shader import agency_shader as S
Entity(model='plane', scale=20, color=color.rgb(0.5,0.5,0.55), shader=S)
Entity(model='cube', position=(0,1.5,5), scale=(20,3,.2), color=color.rgb(.4,.42,.5), shader=S)
for x in (-3,0,3):
    Entity(model='cube', position=(x,.5,0), scale=1, color=color.rgb(.8,.8,.8), shader=S)
Entity(model='sphere', position=(0,.5,-2), color=color.white, shader=S, highlight_color=Vec4(.25,.78,1,.6))
Entity(model='cube', position=(-5,1.2,4.85), scale=(1.6,.9,.05), color=color.black, shader=S).set_shader_input('emission', Vec3(.2,.7,1))
sun = DirectionalLight(shadow_map_resolution=(2048,2048)); sun.color = color.rgb(.25,.3,.45); sun.look_at(Vec3(1,-2,1.5))
AmbientLight(color=color.rgb(.08,.1,.16))
sp = SpotLight(position=(3,4,0), color=color.rgb(1.6,.4,.3)); sp.look_at(Vec3(3,0,0))
sp._light.setAttenuation((1,0,0.02)); sp._light.getLens().setFov(40); sp._light.setExponent(1)
pl = PointLight(position=(-3,1.5,-1.5), color=color.rgb(.2,1.2,1.6)); pl._light.setAttenuation((1,0,.15))
camera.position=(0,6,-12); camera.look_at(Vec3(0,0,1))
n=[0]
def update():
    n[0]+=1
    if n[0]==30:
        base.win.saveScreenshot(Filename('docs/screenshots/_tmp/spike_lights.png')); print('shot'); application.quit()
app.run()
