"""Stage 1 test: room + player + camera rig, scripted input, screenshots, fps."""
import sys, time as _t; sys.path.insert(0, '.')
from ursina import *
from panda3d.core import Filename
app = Ursina(size=(1280,720), development_mode=False, vsync=False)
from game.world.level_base import Level, rgb
from game.world import materials
from game.core.player import Player
from game.core.camera_rig import CameraRig
from game.core import clock
from game.world.characters import Humanoid, Outfit

window.color = color.black
L = Level()
L.floor(-6,-5,6,5,'carpet', uv=0.6)
L.ceiling(-6,-5,6,5)
L.room(-6,-5,6,5, doors={'north':[(5,6.2,2.2)]})
L.wall((-6,5),(6,5)) if False else None
for x in (-3, 0, 3):
    L.block((x,0.38,2), (1.6,0.06,0.8), texture=materials.get('wood'), uv=1.5, spec=.5, shininess=48)
    L.block((x,0.19,2), (1.5,0.36,0.7), texture=materials.get('dark_metal'), collide=False)
L.collision.add_box((0,0.4,2),(8,0.8,0.8))
L.make('cube', (-4.5,1.4,4.9), scale=(1.4,.8,.04), col=color.black, emission=(.1,.5,.9))
L.lights.ambient((0.08,0.1,0.16))
L.lights.directional((1,-2,1.2), (0.35,0.42,0.6), 1.0, bounds=(-6,6,-5,5))
s=L.lights.spot((3,3,2),(3,0,2),(1,0.75,0.45),2.5,fov=50); L.lights.flicker(s)
L.lights.point((-3,2.6,-2),(0.3,0.7,1.0),1.5, radius=6)
L.finalize()
npc = Humanoid(Outfit(jacket=(90,30,40), build='female', hair_style='bun', hair=(80,40,20), has_tie=False), position=(2,0,-2), rotation_y=200)

rig = [None]
P = Player(L.collision, lambda: rig[0])
P.teleport((0,0,-3), 0)
rig[0] = CameraRig(P, L.collision)
P.control_enabled = True; rig[0].control_enabled = True

script = [ (0,  {}), (40, {'w':1}), (130, {'w':0,'d':1}), (220, {'d':0,'s':1,'shift':1}), (330, {'s':0,'shift':0,'a':1}), (460,{'a':0}) ]
shots = {35:'s1_start', 110:'s1_walk', 300:'s1_run', 470:'s1_end'}
n=[0]; t0=[0]; minz=[99]; maxz=[-99]; minx=[99]; maxx=[-99]
def update():
    clock.tick(); L.update(clock.world_dt())
    npc.animate(time.dt, 0); npc.look_yaw = 30
    n[0]+=1; f=n[0]
    for fr, keys in script:
        if f==fr:
            for k,v in keys.items(): held_keys[k]=v
    minz[0]=min(minz[0],P.z); maxz[0]=max(maxz[0],P.z); minx[0]=min(minx[0],P.x); maxx[0]=max(maxx[0],P.x)
    if f==60: t0[0]=_t.time()
    if f in shots: base.win.saveScreenshot(Filename(f'docs/screenshots/_tmp/{shots[f]}.png'))
    if f%20==0 and 200<f<360: print(f, round(P.x,2), round(P.z,2), round(P.velocity.z,2), len(L.collision.boxes))
    if f==480:
        print('fps', round(420/(_t.time()-t0[0]),1)); print('x range', round(minx[0],2), round(maxx[0],2), 'z range', round(minz[0],2), round(maxz[0],2)); print('cam dist', round(rig[0].distance,2)); application.quit()
app.run()
