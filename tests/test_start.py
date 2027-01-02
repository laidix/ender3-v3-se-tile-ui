"""Progress before the first line, with the timing of a real start macro."""
import os,sys
K=os.environ['KLIPPER']+'/klippy';sys.path.insert(0,K)
import shutil;ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));n=K+'/extras/e3v3se_ui.py';os.path.lexists(n) and os.unlink(n);os.symlink(ROOT+'/klipper/e3v3se_ui.py',n)
import extras.e3v3se_ui as U
MACRO='''{% set BED_TEMP = params.BED_TEMP|default(60)|float %}
{% set EXTRUDER_TEMP = params.EXTRUDER_TEMP|default(190)|float %}
M140 S{BED_TEMP}
M104 S150
G92 E0
G28 ; Home all axes
M190 S{BED_TEMP}
BED_MESH_CALIBRATE
SMART_PARK
M109 S{EXTRUDER_TEMP}
LINE_PURGE'''
P=lambda l,m={'START_PRINT':MACRO}:U.plan_start(l,m)
assert P(['START_PRINT BED_TEMP=55 EXTRUDER_TEMP=220'])==(['homing','mesh'],{'bed':55.,'nozzle':220.})
assert P(['START_PRINT'])==(['homing','mesh'],{'bed':60.,'nozzle':190.})
assert P(['M190 S65','M109 S215','G28','G1 X1'],{})==(['homing'],{'bed':65.,'nozzle':215.})
assert P(['A'],{'A':'B','B':'A\nBED_MESH_PROFILE LOAD=default'})==(['load'],{})
assert P(['M140 S0','M104 S0'],{})==([],{})
# the goal is what the printer waits for, not the highest number in the file
G=lambda l,m=None:P(l,m or {'START_PRINT':MACRO})[1]
assert G(['START_PRINT','M140 S55','M104 S220'])=={'bed':60.,'nozzle':190.}
assert G(['M104 S220','START_PRINT BED_TEMP=60 EXTRUDER_TEMP=195'])=={'bed':60.,'nozzle':195.}
assert G(['START_PRINT BED=70 EXTRUDER=230'])=={'bed':60.,'nozzle':190.}
assert G(['M104 S245','M190 S80','M109 S245','M104 S240'],{'X':''})=={'bed':80.,'nozzle':245.}
assert G(['GO HOTEND=205'],{'GO':'HEAT T={params.HOTEND|default(180)|int}','HEAT':'M109 S{params.T|int}'})=={'nozzle':205.}
assert G(['GO'],{'GO':"M190 S{params.BED|default('65')|float}\nM109 S{ params.TOOL_TEMP | default(200) | int }"})=={'bed':65.,'nozzle':200.}
assert G(['GO EXTRUDER_TEMP=210'],{'GO':'{% set t = params.EXTRUDER_TEMP|float %}\nM109 S{t - 30}\nM104 S{t}'})=={'nozzle':210.}
assert G(['GO EXTRUDER_TEMP=210'],{'GO':'M109 S{printer.extruder.target}'})=={'nozzle':210.}
assert G(['LOOP EXTRUDER_TEMP=200'],{'LOOP':'LOOP\nM109 S{params.EXTRUDER_TEMP|default(150)}'})['nozzle']==200.
# commands inside template tags, and macros that call macros under a condition
assert P(['GO'],{'GO':"{% if printer.toolhead.homed_axes != 'xyz' %} G28 {% endif %}\n{% if params.MESH %}LEVEL{% endif %}",'LEVEL':'{% set x = 1 %}\n  BED_MESH_CALIBRATE'})==(['homing','mesh'],{})
assert P(['GO'],{'GO':"{% set G28 = 1 %}\nM118 no G28 here"})==([],{})
# what is switched off with a comment does not count
assert P(['GO'],{'GO':"G28 ; Home, no BED_MESH_CALIBRATE\n;BED_MESH_CALIBRATE\n  ; M109 S260\nM109 S190\n{# M190 S99\nBED_MESH_PROFILE LOAD=x #}\nM118 BED_MESH_CALIBRATE is off"})==(['homing'],{'nozzle':190.})
assert P(['GO'],{'GO':'BED_MESH_PROFILE REMOVE=old'})==([],{}) and P(['GO'],{'GO':'_BED_MESH_CALIBRATE'})==(['mesh'],{})
# steps the macro leaves out
def skip(homes,levels):
    s=U.PrintStart(0.,['homing','mesh'],{'bed':60.,'nozzle':200.},{'bed':25.,'nozzle':25.},'old',{});out=[];gone=[]
    for t in range(1,200):
        if homes and t==5:s.homing(t,False)
        if homes and t==20:s.homing(t,True)
        mesh='old' if not levels or t<60 else None if t<120 else 'new'
        s.update(t,{'bed':(min(60,25+t),60),'nozzle':(min(200,25+2*t),200)},mesh,0);out.append(s.percent);gone.append(set(s.skipped))
    assert out==sorted(out) and out[-1]<=99;return gone,out[-1]
gone,p=skip(True,True);assert gone[-1]==set() and p>=95
gone,p=skip(False,True);assert gone[-1]=={'homing'} and p>=95,p
gone,p=skip(True,False);assert gone[-1]=={'mesh'} and gone[50]==set() and p>=95,p
gone,p=skip(False,False);assert gone[-1]=={'homing','mesh'} and p>=95,p
import tempfile
def commands(text):
    f=tempfile.mktemp();open(f,'w').write(text);r=U.start_commands(f);os.unlink(f);return r
BODY='START_PRINT BED_TEMP=60 EXTRUDER_TEMP=190\nG90\n;LAYER_CHANGE\n;TYPE:Skirt\nG1 X1 E1\n;TYPE:Outer wall\nM104 S999\n'
for head in('; thumbnail begin\n; abc\nM73 P0\n;TYPE:Custom\n',';TYPE:CUSTOM\n',''):
    c=commands(head+BODY);assert 'M104 S999' not in c and P(c)==(['homing','mesh'],{'bed':60.,'nozzle':190.}),c
def run(learned,old_mesh='old'):
    """Bed 25-60 at .35/s, nozzle 2/s; returns percents, lessons and real length."""
    steps,goals=P(['START_PRINT BED_TEMP=60 EXTRUDER_TEMP=190']);bed=noz=25.;t=100.;mesh=old_mesh
    s=U.PrintStart(t,steps,goals,{'bed':bed,'nozzle':noz},mesh,learned);out=[];state='home';left=20;n=0;log=[]
    s.homing(t,False)
    while 1:
        t+=1;target=190 if state in('final','purge') else 150
        bed=min(60,bed+.35);noz=min(target,noz+2)
        if state=='home':
            left-=1
            if not left:s.homing(t,True);state='bed'
        elif state=='bed' and bed>=60:state='mesh';mesh=None;s.update(t,{'bed':(bed,60),'nozzle':(noz,target)},mesh,25)
        elif state=='mesh':
            n+=1
            if n%4==0:s.tap()
            if n==100:mesh='new';state='final'
        elif state=='final' and noz>=190:state='purge';left=12
        elif state=='purge':
            left-=1
            if not left:return out,s.lessons(t),t-100
        s.update(t,{'bed':(bed,60),'nozzle':(noz,target)},mesh,25);out.append(s.percent)
        assert ('mesh' in s.done)==(state in('final','purge')) and ('nozzle' in s.done)==(noz>=188),(state,s.done)
        if state in('home','bed','mesh'):assert s.percent<92,(state,s.percent)
first,learned,length=run({});second,_,_=run(learned)
for o in(first,second):assert o==sorted(o) and o[-1]<=99
worst=lambda o:max(abs(p-100*(k+1)/length) for k,p in enumerate(o))
print('start OK: off by at most %d%% at first, %d%% once learned'%(worst(first),worst(second)));assert worst(second)<=18,worst(second)
run({},None)

# G28 with Klipper's own parser: finished only once Z is homed, errors pass through
import gcode
class R:
    def mutex(s):return __import__('contextlib').nullcontext()
    def register_callback(s,*a):pass
class Pr:
    command_error=gcode.CommandError
    def get_reactor(s):return R()
    def register_event_handler(s,*a):pass
    def get_start_args(s):return {}
    def send_event(s,*a):pass
    def invoke_shutdown(s,*a):raise AssertionError(a)
g=gcode.GCodeDispatch(Pr());axes=[''];seen=[]
def g28(c):
    seen.append(dict(c.get_command_parameters()));which=[a for a in 'XYZ' if c.get(a,None) is not None] or 'XYZ'
    if 'FAIL' in axes:raise g.error('no trigger')
    axes[0]+=''.join(which).lower()
g.register_command('G28',g28);ui=U.E3v3seUI.__new__(U.E3v3seUI);ui.gcode=g;ui.home_command=ui.level_command=None;ui.homed_at=[];ui.start=None;ui._now=lambda:1.;ui._homed=lambda a:a in axes[0]
ready=U.e3v3se_display.E3v3seDisplay.handle_ready;U.e3v3se_display.E3v3seDisplay.handle_ready=lambda s:None
ui.beeper=None;ui.handle_ready();ui.handle_ready();U.e3v3se_display.E3v3seDisplay.handle_ready=ready
g.is_printer_ready=True;g.gcode_handlers=g.ready_gcode_handlers;done=lambda:[f for _,f in ui.homed_at]
g._process_commands(['G28 X Y'],need_ack=False);assert done()==[False],done()
g._process_commands(['G28 Z0 ; probe'],need_ack=False);assert done()==[False,False,True] and seen==[{'G':'28','X':'','Y':''},{'G':'28','Z':'0'}],(done(),seen)
axes[:]=['','FAIL']
try:g._process_commands(['G28'],need_ack=False);raise AssertionError('error was swallowed')
except gcode.CommandError as e:assert 'no trigger' in str(e)
assert done()[-1] is False;# leveling is noticed at once, also without an old mesh (after a restart)
mesh=[None];during=[]
def level(gcmd):
    during.append((dict(gcmd._params),'mesh' in ui.start.active,'mesh' in ui.start.done))
    if fail[0]:raise g.error('probe failed')
    mesh[0]='new'
fail=[False];g.register_command('BED_MESH_CALIBRATE',level);ui._mesh=lambda:(mesh[0],25);ui.refresh=lambda:None;ui.level_command=None;ui.home_command=g28
class Stop(Exception):pass
def ready(s):raise Stop
import extras.e3v3se_display as ED;keep=ED.E3v3seDisplay.handle_ready;ED.E3v3seDisplay.handle_ready=ready
try:ui.handle_ready()
except Stop:pass
ED.E3v3seDisplay.handle_ready=keep
for steps in(['homing','mesh'],['homing']):
    mesh[0]=None;during.clear();ui.start=U.PrintStart(0.,list(steps),{'bed':60.},{'bed':25.,'nozzle':25.},None,{})
    g._process_commands(['BED_MESH_CALIBRATE PROFILE=default ADAPTIVE=1'],need_ack=False)
    assert during==[({'PROFILE':'default','ADAPTIVE':'1'},True,False)] and 'mesh' in ui.start.done,(during,ui.start.done)
    ui.start.update(2.,{'bed':(40,60),'nozzle':(30,0)},'new',25)
fail[0]=True;mesh[0]=None;ui.start=U.PrintStart(0.,['mesh'],{},{'bed':25.,'nozzle':25.},None,{})
try:g._process_commands(['BED_MESH_CALIBRATE'],need_ack=False);raise AssertionError('error was swallowed')
except g.error:pass
assert 'mesh' in ui.start.active and 'mesh' not in ui.start.done
print('homing and leveling OK')
# M117 and M118 with Klipper's own parser and modules still do their work, and are shown, too
from extras import display_status,respond
class Cs:
    def __init__(s,p):s.p=p
    def get_printer(s):return s.p
    def getchoice(s,k,c,d):return c[d]
    def get(s,k,d):return d
g2=gcode.GCodeDispatch(Pr());Pr.lookup_object=lambda s,n,*a:g2;said=[];g2.register_output_handler(said.append)
status=display_status.DisplayStatus(Cs(Pr()));respond.HostResponder(Cs(Pr()))
ui2=U.E3v3seUI.__new__(U.E3v3seUI);ui2.gcode=g2;ui2.popups=U.Popups();ui2.settings={'popups':True};ui2._now=lambda:50.;ui2.refresh=lambda:None;ui2.home_command=ui2.level_command=len;beeps=[];ui2.beeper=type('B',(),{'play':lambda s,l,wait=True:beeps.append(l)})();ui2.settings['sounds']='all'
U.e3v3se_display.E3v3seDisplay.handle_ready=lambda s:None;ui2.handle_ready();ui2.handle_ready();U.e3v3se_display.E3v3seDisplay.handle_ready=ready
g2.is_printer_ready=True;g2.gcode_handlers=g2.ready_gcode_handlers
g2._process_commands(['M117 Insert the "blue" filament'],need_ack=False);assert status.message=='Insert the "blue" filament'==ui2.popups.show(50.),(status.message,ui2.popups.text)
g2._process_commands(['M118 Door is open'],need_ack=False);assert said==['echo: Door is open'] and ui2.popups.show(52.)=='Door is open',said
g2._process_commands(['M117'],need_ack=False);assert status.message is None and ui2.popups.show(58.) is None
# M300 beeps, a macro with that name is kept
g2._process_commands(['M300 S880 P200','M300'],need_ack=False);assert beeps==[(200,),(100,)],beeps
g2.register_command('M300',None);mine=[];g2.register_command('M300',lambda c:mine.append(1));U.e3v3se_display.E3v3seDisplay.handle_ready=lambda s:None;ui2.handle_ready();U.e3v3se_display.E3v3seDisplay.handle_ready=ready
g2._process_commands(['M300 P200'],need_ack=False);assert mine==[1] and len(beeps)==2
print('messages OK')
# Klipper's own knob code also tells when it is pressed and let go
from extras.display.menu_keys import MenuKeys
class Knob(MenuKeys):
    def __init__(s):
        s.got=[];s.callback=lambda k,t:s.got.append(k);s.is_short_click=False;s.click_timer=None
        s.reactor=type('R',(),{'NEVER':9e9,'update_timer':lambda *a:None})()
U.report_presses(Knob);U.report_presses(Knob);assert 'reports_presses' not in vars(MenuKeys)
k=Knob();k.click_callback(1.,1);k.click_callback(1.2,0);assert k.got==['press','release','click'],k.got
k=Knob();k.click_callback(1.,1);k.long_click_event(1.8);k.click_callback(3.,0);assert k.got==['press','long_click','release'],k.got
print('knob OK')
# QR codes: every size against another program, if it is there
try:import qrcode;from qrcode.util import QRData
except ImportError:qrcode=None
for text in('a','http://10.0.0.1','http://192.168.178.50',U.HELP,'x'*17,'x'*18,'y'*32,'y'*53,'z'*54,'z'*78,'Grüße '*13,'w'*106):
    rows=U.qr_code(text);n=len(rows);assert n in(21,25,29,33,37) and all(len(r)==n for r in rows)
    back=[[False]*n for _ in range(n)]
    for a,b,c,d_ in U.merged(rows):
        for y in range(b,d_+1):
            for x in range(a,c+1):back[y][x]=True
    assert back==rows
    if qrcode:
        same=[]
        for m in range(8):
            q=qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_L,border=0,mask_pattern=m);q.add_data(QRData(text.encode(),mode=4));q.make(fit=True);same.append([[bool(v) for v in row] for row in q.get_matrix()])
        assert rows in same,text
print('QR codes OK')

class Cf:
    def __init__(s,**v):s.v=v
    def getsection(s,n):return type('S',(),{'getfloat':lambda q,k,d,note_valid=True:s.v.get(n,d)})()
assert U.travel_size(Cf(stepper_x=230.,stepper_y=235.5))==(230,235) and U.travel_size(Cf(stepper_x=-5.))==(220,220) and U.travel_size(None)==(220,220)
print('skipped steps and bed size OK')
