import sys;sys.path.insert(0,'.')
import mock as A
from menus import *
F=['benchy_PLA','loading-bar-fidget','spool_holder_right','temp_tower_190_230','fan_duct_v5_PETG','cable_clip_x8']
def files(w,h):
    n=99 if w<h else 99
    cut=lambda t:t if len(t)<=(w-60)//8 else t[:(w-60)//8-1]+'~'
    s=menu(w,h,'folder','Print',[B,('folder','parts','>')]+[('print','') for _ in F],2);i=S(w,h);i.i=s;i.d=ImageDraw.Draw(s);y=28+62
    for k,t in enumerate(F[:(h-24-28)//31-2]):i.m(38,y+15,cut(t),BK if k==0 else WH);y+=31
    return s
def ready(w,h):
    s=S(w,h);wide=w>h;s.t(12,20,'benchy_PLA',17,OR,wg=700);s.d.rectangle((12,34,w-13,35),TI)
    x,y,ww,hh=(12,46,150,146) if wide else (12,46,216,146);rr(s,(x,y,x+ww,y+hh),6,(38,46,46));cx=x+ww//2;cy=y+hh//2;q=34
    for p,c in((((0,-q),(q*1.1,-q*.45),(0,q*.1),(-q*1.1,-q*.45)),(255,140,60)),(((-q*1.1,-q*.45),(0,q*.1),(0,q*1.1),(-q*1.1,q*.55)),OR),(((q*1.1,-q*.45),(0,q*.1),(0,q*1.1),(q*1.1,q*.55)),(150,64,8))):s.d.polygon([(cx+a,cy+b) for a,b in p],c)
    R=(('Time','47m'),('Filament','PLA 30g'),('Spool','640g'),('Nozzle','190 °C'),('Bed','60 °C'))
    if wide:
        for k,(a,b) in enumerate(R):s.t(174,56+k*28,a,12,SI);s.t(w-12,56+k*28,b,14,a='rm')
    else:
        for k,(a,b) in enumerate(R[:3]):s.t(12,210+k*24,a,13,SI);s.t(w-12,210+k*24,b,14,a='rm')
    buttons(s,['Print','Layers','Back'],0);return s.i
def move(w,h):
    r=[B]
    s=menu(w,h,'move','Move axis',[B,('home','Auto home'),('blank','Move X','110.0'),('blank','Move Y','110.0'),('blank','Move Z','10.0'),('blank','Extruder','0 mm'),('motor','Disable motors')],2,edit=True)
    i=S(w,h);i.i=s;i.d=ImageDraw.Draw(s)
    for k,c in enumerate('XYZE'):
        if 28+31*(k+3)<=h-24:i.t(20,28+31*(k+2)+15,c,15,BK if k==0 else OR,'mm',700)
    return s
old=S.ic
S.ic=lambda s,x,y,n,z=20,bg=BK,fg=WH,ac=OR:None if n=='blank' else old(s,x,y,n,z,bg,fg,ac)
pre=[B,('preheat','PLA','200/60'),('preheat','PETG','230/80'),('preheat','TPU','220/50'),('nozzle','Nozzle','0'),('preheat','Bed','0'),('cool','Cooldown')]
fil=[B,('load','Load filament'),('back','Unload filament'),('load','Change filament'),('nozzle','Purge'),('info','Spool','PLA 640g')]
inf=[B,('preheat','Temperature graph','>'),('z','Bed mesh','>'),('print','Statistics','>'),('nozzle','Sensors','>'),('info','Printer and Pi','>')]
opt=[('speed','Tune','>'),('pause','Pause'),('stop','Stop'),('print','Layers'),('back','Back to the print')]
tem=[B,('nozzle','Nozzle','215'),('preheat','Bed','60'),('cool','Fan','0%'),('cool','Cooldown')]
def sensors(w,h):
    s=S(w,h);head(s,'nozzle','Sensors');y=42
    for a,b in(('Nozzle','24.3 °C'),('Bed','23.1 °C'),('Raspberry Pi','48.2 °C'),('Filament sensor','Loaded'),('Part fan','0%'),('Position','X110 Y110 Z10')):
        s.t(12,y,a,14,SI);s.t(w-12,y,b,14,a='rm');s.d.line((12,y+13,w-13,y+13),LI);y+=26
    foot(s);return s.i
def rest(w,h):return [('Print: files',files(w,h)),('Before the print',ready(w,h)),('Click while printing',menu(w,h,'print','benchy_PLA',opt,0,**P)),
 ('Preheat',menu(w,h,'preheat','Preheat',pre,1)),('Filament',menu(w,h,'load','Filament',fil,1)),('Temperature and fan',menu(w,h,'nozzle','Temperature',tem,1,**P)),
 ('Move axis: changing X',move(w,h)),('Info',menu(w,h,'info','Info',inf,1)),('Sensors',sensors(w,h)),
 ('Error',prompt(w,h,'Heater error',['The nozzle stopped heating.','Check the cable, then restart.'] if w>h else ['The nozzle stopped','heating. Check the','cable, then restart.'],['Restart','Back'],0,'warn')),
 ('Filament ran out',prompt(w,h,'Filament ran out',['The print is paused.','Load a new spool.'],['Load','Stop'],0,'load')),
 ('Print done',prompt(w,h,'Print done',['benchy_PLA','47m, 30g used'],['OK','Print again'],0,'print'))]
sheet(rest(320,240),3,2,'Tile UI 2.0: the other screens (sideways)','more-sideways.png')
sheet(rest(240,320),6,2,'Tile UI 2.0: the other screens (upright)','more-upright.png')
