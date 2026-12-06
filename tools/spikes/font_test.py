import sys; sys.path.insert(0,'.')
from ursina import *
from panda3d.core import Filename
app = Ursina(size=(960,540), development_mode=False)
application.asset_folder = Path('.').resolve()
window.color = color.rgb(.05,.08,.12)
t1 = Text('OPERATION: PHANTOM  Rajdhani', font='assets/fonts/Rajdhani-SemiBold.ttf', scale=2.5, y=.2, origin=(0,0))
t2 = Text('MISSION 01 // THE LEAK  ShareTechMono', font='assets/fonts/ShareTechMono-Regular.ttf', scale=1.5, y=0, origin=(0,0), color=color.cyan)
t3 = Text('Default font body text for comparison', scale=1.2, y=-.15, origin=(0,0))
p = Entity(parent=camera.ui, model=Quad(radius=.02), scale=(.6,.12), y=-.3, color=color.rgba(20/255,30/255,48/255,.9))
n=[0]
def update():
    n[0]+=1
    if n[0]==5: base.win.saveScreenshot(Filename('docs/screenshots/_tmp/font.png')); application.quit()
app.run()
