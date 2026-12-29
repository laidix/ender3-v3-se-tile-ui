"""Run the real module against a fake printer and an emulated display.

The emulator decodes the bytes the module sends and uses the pictures of the
built firmware. Environment: TJC_TOOLS, KLIPPER (checkout of the display fork),
ACCENT (orange or green). Run tools/build.py with a stock file first.
Screenshots end up in build/screens-<accent>/.
"""
import threading,http.server,json,sys,os,heapq,struct,subprocess,shutil,time as T
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));os.chdir(ROOT)
R=os.environ['TJC_TOOLS'];K=os.environ['KLIPPER']+'/klippy'
[shutil.copy('klipper/'+n,K+'/extras/') for n in('e3v3se_ui.py','e3v3se_layers.py')];sys.path[:0]=[K,R]
T.sleep=lambda s:None
import logging;errs=[]
class Log(logging.Handler):
    def emit(s,r): errs.append(r.getMessage()+' '+(str(r.exc_info[1]) if r.exc_info else ''))
logging.getLogger().addHandler(Log())
from PIL import Image,ImageDraw,ImageFont
ACC=os.environ.get('ACCENT','orange');WIDE=os.environ.get('LAYOUT')=='sideways';W,H=(320,240) if WIDE else (240,320);BUILD=f'{ROOT}/build/{ACC}'+'-sideways'*WIDE;DEC=BUILD+'/decoded'
shutil.rmtree(DEC,ignore_errors=True);subprocess.run([sys.executable,R+'/extract_all.py','-f',BUILD+'/TJC_SET/tjc.tft','-o',DEC],check=True,stdout=subprocess.DEVNULL)
import glob,re
IM={int(re.search(r'id(\d+)',f)[1]):f for f in glob.glob(DEC+'/*.png')}
BASE={0:1,4:382,6:582,9:782,12:982,15:1182,17:1382,27:2382}
sys.path.insert(0,ROOT+'/tests');import script;SCRIPT=script.Script(BUILD+'/TJC_SET/tjc.tft')
import tjc_fonts;FONTS=tjc_fonts.read(open(BUILD+'/TJC_SET/tjc.tft','rb').read())
c565=lambda v:((v>>11)<<3,((v>>5)&63)<<2,(v&31)<<3)
class Panel:
    def __init__(s):s.i=Image.new('RGB',(W,H),(90,0,90));s.d=ImageDraw.Draw(s.i);s.b=b'';s.n=0
    def feed(s,b):
        s.b+=bytes(b)
        while b'\xcc\x33\xc3\x3c' in s.b:
            f,s.b=s.b.split(b'\xcc\x33\xc3\x3c',1);assert f[0]==0xAA,f;s.cmd(f[1:]);s.n+=1
    def cmd(s,f):
        o=f[0]
        if o==0x40: s.fg,s.bg=struct.unpack('>2H',f[1:5])
        elif o==0x34: s.rot=f[3]
        elif o in(0x59,0x5B,0x5C):
            assert len(f)==9;c=s.fg;x0,y0,x1,y1=struct.unpack('>4H',f[1:9]);assert x0<=x1<W and y0<=y1<H,(x0,y0,x1,y1)
            if o==0x5B and x0<=1 and y0<=1:SCRIPT.v['var_c']=c;(_,_,_,_,c),=SCRIPT.run(b'\xaa'+f+b'\xcc\x33\xc3\x3c')[0]
            s.d.rectangle((x0,y0,x1,y1),fill=c565(c) if o==0x5B else None,outline=c565(c))
        elif o==0x97:
            x,y,l,m,p=struct.unpack('>HHBBH',f[1:9]);i=Image.open(IM[BASE[l]+p]).convert('RGB');assert x+i.width<=W and y+i.height<=H,(l,p,x,y);s.i.paste(i,(x,y))
        elif o==0x71:
            p,x0,y0,x1,y1,x,y=struct.unpack('>7H',f[1:]);i=Image.open(IM[p]).convert('RGB');assert x1<i.width and y1<i.height;s.i.paste(i.crop((x0,y0,x1+1,y1+1)),(x,y))
        elif o in(0x56,0x51):
            v=struct.unpack('>%dH'%((len(f)-1)//2),f[1:]);s.d.line(list(zip(v[::2],v[1::2])),fill=c565(s.fg))
        elif o==0x09:
            for x,y,w,h,c in SCRIPT.run(b'\xaa'+f+b'\xcc\x33\xc3\x3c')[0]:assert x+w<=W and y+h<=min(H,256);s.d.rectangle((x,y,x+w-1,y+h-1),fill=c565(c))
        elif o==0x98:
            x,y=struct.unpack('>HH',f[1:5]);fg,bg=struct.unpack('>HH',f[8:12]);t=f[12:].decode()
            font=FONTS[f[7]];a,b=c565(fg),c565(bg);G=[font.glyphs[ord(ch)-32] for ch in t];assert x+sum(g[1] for g in G)<=W and y+font.height<=H,(x,y,t)
            for g in G:
                for k,v in enumerate(tjc_fonts.unpack(g[3])[:g[1]*font.height]):s.i.putpixel((x+k%g[1],y+k//g[1]),tuple((q*(8-v)+p*v)//8 for p,q in zip(a,b)))
                x+=g[1]
        elif o in(0x5F,):pass
        else: raise Exception(hex(o))
P=Panel()
class HS(http.server.BaseHTTPRequestHandler):
    def log_message(s,*a):pass
    def out(s,o):
        b=json.dumps({'result':o}).encode();s.send_response(200);s.send_header('Content-Length',str(len(b)));s.end_headers();s.wfile.write(b)
    def do_GET(s):
        if s.path=='/server/history/totals':return s.out({'job_totals':{'total_jobs':128,'total_time':9e5,'total_print_time':734400.,'total_filament_used':912345.,'longest_job':9e4,'longest_print':61200.}})
        assert s.path=='/server/spoolman/status';s.out({'spoolman_connected':True,'pending_reports':[],'spool_id':SID[0]})
    def do_POST(s):
        q=json.loads(s.rfile.read(int(s.headers['Content-Length'])))
        if s.path=='/server/spoolman/spool_id':SID[0]=q['spool_id'];return s.out(q)
        if q=={'request_method':'GET','path':'/v1/spool'}:return s.out(SP)
        assert q=={'request_method':'GET','path':'/v1/spool/%d'%SID[0]};s.out(dict(SP[SID[0]-1],remaining_weight=LEFT[0]))
LEFT=[640.4];SID=[2]
SP=[{'id':n+1,'remaining_weight':w,'filament':{'name':a,'material':m,'color_hex':c}} for n,(a,m,c,w) in enumerate([('Signal Red','PETG','D21E1E',812.),('Galaxy Black','PLA',None,640.4),('Sky Blue','PLA','2F8FE0',233.),('Jet Black','PETG','101010',950.),('Very long filament name here','PLA','F2F2F2',55.)])]
hs=http.server.HTTPServer(('127.0.0.1',7199),HS);ht=threading.Thread(target=hs.serve_forever,daemon=True);ht.keep=1;ht.start()
class Reactor:
    NOW=0.;NEVER=9e15
    def __init__(s):s.t=0.;s.tm=[]
    def monotonic(s):return s.t
    def register_timer(s,cb,w=9e15):h=[w,cb];s.tm.append(h);return h
    def update_timer(s,h,w):h[0]=w
    def register_callback(s,cb,w=0.):
        def one(e):cb(e);return s.NEVER
        s.register_timer(one,w)
    register_async_callback=register_callback
    def mutex(s):return None
    def run(s,d):
        end=s.t+d
        while 1:
            for th in threading.enumerate():
                while th is not threading.main_thread() and not getattr(th,'keep',0) and th.is_alive():th.join(.01)
            h=min(s.tm,key=lambda h:h[0])
            if h[0]>end:break
            s.t=max(s.t,h[0]);h[0]=s.NEVER;w=h[1](s.t)
            if h[0]==s.NEVER:h[0]=w if w is not None else s.NEVER
        s.t=end
class Err(Exception):pass
class O:
    def __init__(s,**k):s.__dict__.update(k)
class Stat:
    def __init__(s,**k):s.s=k
    def get_status(s,e=None):return s.s
RE=Reactor();log=[]
gm=Stat(homing_origin=[0,0,-0.05,0],extrude_factor=1.,absolute_coordinates=True,absolute_extrude=True,speed=50,speed_factor=1.,gcode_position=[110.,110.,10.,0.])
bed=Stat(temperature=23.4,target=0.);bed.heater=O(max_temp=100)
ex=Stat(temperature=24.2,target=0.,can_extrude=False);ex.get_heater=lambda:O(max_temp=300)
ps=Stat(filename='',state='standby',print_duration=0.,message='')
sd=Stat(progress=0.,is_active=False,file_size=0);sd.gcode=None;sd.sdcard_dirname='/tmp/e3v3se-ui-test'
shutil.rmtree('/tmp/e3v3se-ui-test',ignore_errors=True);os.makedirs('/tmp/e3v3se-ui-test/parts')
import base64
for k in(1,2,3,4):shutil.copy(R+f'/thumbnail_{k}.gcode',f'/tmp/e3v3se-ui-test/thumb{k}.gcode')
for n in ['bracket_v2_PLA_2h22m','benchy_0.2mm_PLA','cable_clip_x12','fan_duct_v5_PETG','spool_holder_left','spool_holder_right','temp_tower_190_230','a_very_long_file_name_that_does_not_fit_on_screen','müller_größe','parts/gear','parts/axle']:
    open(f'/tmp/e3v3se-ui-test/{n}.gcode','w').write('G28\n'*9+'; filament used [g] = 34.21\n; estimated printing time (normal mode) = 2h 22m 10s\n; layer_height = 0.2\n')
sd.get_file_list=lambda x:sorted((os.path.relpath(os.path.join(r,f),'/tmp/e3v3se-ui-test'),1) for r,_,fs in os.walk('/tmp/e3v3se-ui-test') for f in fs)
th=Stat(position=[0,0,0,0],homed_axes='',axis_minimum=[-1,-8,-3,0],axis_maximum=[230,230,250,0])
mp=O(status={'is_active':False,'z_position':None})
HOME=[]
class G:
    ready_gcode_handlers={'M117':1}
    def register_command(s,c,f,**k):
        if f is None:return HOME.append
        s.ready_gcode_handlers[c]=f
    def run_script(s,x):
        log.append(x)
        if x=='BAD':raise Err('Unknown command:"BAD"')
        m=re.match(r'M104 S(\d+)',x)
        if m:ex.s['target']=float(m[1])
        m=re.search(r'M140 S(\d+)',x)
        if m:bed.s['target']=float(m[1])
        if x=='G28':th.s['homed_axes']='xyz'
        m=re.match(r'SET_GCODE_OFFSET Z=(\S+)',x)
        if m:gm.s['homing_origin'][2]=float(m[1])
        m=re.match(r'M220 S(\d+)',x)
        if m:gm.s['speed_factor']=int(m[1])/100
        if x.startswith('SDCARD'):ps.s.update(state='printing',filename='bracket_v2_PLA_2h22m.gcode');sd.s.update(file_size=9,is_active=True)
        if x=='PAUSE':ps.s['state']='paused'
        if 'BED_MESH_CALIBRATE' in x:
            import math
            BM.s.update(profile_name='default',probed_matrix=[[.12*math.sin(i*.9)+.05*j-.13 for i in range(5)] for j in range(5)]);ob['configfile'].s['save_config_pending']=True
        m=re.match(r'EXCLUDE_OBJECT NAME=(\S+)',x)
        if m:EO.s['excluded_objects'].append(m[1])
        if x=='RESUME':ps.s['state']='printing'
        if x=='CANCEL_PRINT':ps.s['state']='cancelled'
    run_script_from_command=run_script
EO=Stat(objects=[],excluded_objects=[],current_object=None);BM=Stat(profile_name='',mesh_min=(0,0),mesh_max=(0,0),probed_matrix=[[]],mesh_matrix=[[]],profiles={})
ob=dict(motion_report=Stat(live_velocity=183.4,live_extruder_velocity=4.8),exclude_object=EO,bed_mesh=BM,gcode=G(),gcode_move=gm,heater_bed=bed,extruder=ex,fan=Stat(speed=0.),print_stats=ps,virtual_sdcard=sd,toolhead=th,configfile=Stat(config={}),manual_probe=mp,display_status=Stat(message=None))
MESH=[None];BM.get_mesh=lambda:MESH[0];BM.bmc=O(probe_helper=O(probe_points=[0]*25));ob['display_status'].message=None
sd.gcode=ob['gcode'];sd.gcode.error=Err
import extras.e3v3se_display as ED
class Br:
    def __init__(s,c):s.level=0.;s.t=0.;s.peak=0
    def register_callback(s,c):pass
    def write(s,b):
        s.level=max(0,s.level-(RE.t-s.t)*11520);s.t=RE.t;s.level+=len(b);s.peak=max(s.peak,s.level);assert len(b)<=57;assert s.level<=192;P.feed(b)
ED.E3V3SEPrinterSerialBridge=Br;ED.E3V3SEMenuKeys=lambda *a:None
EV={}
class Pr:
    command_error=Err
    def get_reactor(s):return RE
    def lookup_objects(s,m):return [(n,o) for n,o in ob.items() if n.split()[0]==m]
    def lookup_object(s,n,default=0):
        if n not in ob and default==0:raise Err(n)
        return ob.get(n,default)
    def add_object(s,n,o):ob[n]=o
    def register_event_handler(s,n,f):EV[n]=f
    def get_start_args(s):return {'software_version':'v0.12.0-450-g0f707cd'}
    def get_state_message(s):return 'x'
class C:
    def __init__(s,n='e3v3se_ui',v={}):s.n=n;s.v=v
    def get_printer(s):return Pr()
    def get_name(s):return s.n
    def getboolean(s,k,d=None):return d
    def get(s,k,d=None):return 'http://127.0.0.1:7199' if k=='moonraker_url' else s.v.get(k,d)
    def getint(s,k,d=None,minval=None):return d
    def getchoice(s,k,ch,d=None):return ch[os.environ.get('LAYOUT',d)] if k=='layout' else ch[ACC]
    def getfloat(s,k,d=None,above=None,minval=None):return float(os.environ.get('ZOOM',d)) if k=='model_zoom' else d
    def getintlist(s,k,d=None,count=None):return d
    def getsection(s,n):return O(getfloat=lambda k,d,note_valid=0:{'position_min':-3.,'position_max':250.}[k])
import extras.e3v3se_ui as U
ui=U.load_config(C());shots=[]
def snap(n):shots.append((n,P.i.copy()))
def key(*ks,w=.4):
    for k in ks:ui.key_event(k,RE.t);RE.run(w)
D='down';CL='click'
def top():return ui.screen.title
tb={}
ui.handle_ready();RE.run(4);snap('Home')
key(CL);snap('Files');assert top()=='files'
key(*[D]*10);snap('Files scrolled');key(*['up']*12);key(D,CL);snap('Subfolder');key(CL);assert ui.subdir==''
names=[r.text for r in ui.screen.rows];key(*[D]*names.index('bracket_v2_PLA_2h22m'));key(CL);snap('Start print')
key(D,CL);key(CL);assert top()=='main'
def go(*labels):
    for l in labels:
        rows=ui.screen.rows;n=[(x.label or x.text) for x in rows].index(l)
        while ui.screen.sel<n:key(D,w=.1)
        while ui.screen.sel>n:key('up',w=.1)
        RE.run(.4);key(CL)
def home(n):
    ui.Goto_MainMenu();RE.run(.5);assert ui.screen.kind=='home',ui.screen.kind;key(*[D]*n,w=.1);key(CL)
key(D);snap('Home: preheat');key(D);snap('Home: filament');key('up','up')
home(1);key(D);snap('Preheat');key(CL);assert ex.s['target']==200 and bed.s['target']==60,log;go('back');assert ui.screen.sel==1
home(3);snap('Control');go('heat');key(D,CL,'fast_down',D);snap('Editing nozzle');key(CL);assert ex.s['target']==211,ex.s;go('back');assert top()=='control' and ui.screen.sel==2
go('axis');key(D,D,CL,D,CL);snap('Not homed');assert top()=='message';key(CL);assert top()=='move'
key('up',CL);assert log[-1]=='G28';RE.run(1);assert top()=='move'
key(D,CL,'fast_down',CL);snap('Move');assert 'G1 X120.00 F5000' in log[-1]
key(D,D,D,CL,D,CL);assert top()=='message';key(CL)
go('back');ui.custom_macros[:]=[];go('macros');snap('No macros');key(CL);assert top()=='control'
C1=C('e3v3se_display MACRO1',{'gcode':'LOAD_FILAMENT','label':'Load filament'});ED.load_config_prefix(C1);ED.load_config_prefix(C('e3v3se_display MACRO2',{'gcode':'BAD','label':'Clean nozzle'}))
go('macros');key(D);snap('Macros');key(CL);assert log[-1]=='LOAD_FILAMENT';key(D,CL);snap('Error');key(CL,'up','up',CL);go('back');assert ui.screen.sel==3
home(4);key(D);snap('Settings');key(CL,'fast_down','fast_down','up',CL);assert abs(gm.s['homing_origin'][2]-(-0.02))<1e-6,gm.s
home(5);snap('Info');key(CL);assert ui.screen.sel==5
ob['gcode'].run_script('SDCARD_PRINT_FILE');ex.s.update(temperature=215.,target=215.);bed.s.update(temperature=60.,target=60.)
RE.run(2);sd.s['progress']=.42;ps.s['print_duration']=58*60.;RE.run(2);assert ui.screen.kind=='view';snap('Printing');key(CL);assert ui.screen.kind=='print'
key('up',CL,D);snap('Tune');key(CL,*[D]*5);key(CL);assert log[-1]=='M220 S105'
key('up',CL);key(CL);RE.run(1.5);snap('Paused');key(CL);RE.run(1.5);assert ps.s['state']=='printing'
key(D,CL);snap('Stop print');key(CL);assert top()=='printing'
sd.s['progress']=1.;RE.run(2);sd.s['file_size']=0;ps.s['state']='complete';RE.run(3.5);snap('Print done');key(CL);assert ui.screen.kind=='again';key(CL);assert ui.screen.kind=='home'
ps.s['state']='printing';RE.run(2);key(CL,D,CL,D,CL);RE.run(2);assert ps.s['state']=='cancelled' and top()=='main'
mp.status={'is_active':True,'z_position':5.};RE.run(2);key(D);assert log[-1]=='TESTZ Z=-1.0';key(CL);snap('Z calibration');key('long_click');mp.status={'is_active':False};RE.run(2)
assert log.count('ACCEPT')==1
key(CL);ns=[r.text for r in ui.screen.rows];key(*[D]*ns.index('thumb3'));key(CL);t0=RE.t
while ui.lcd.running:RE.run(.05)
print('start screen draw %.1fs'%(RE.t-t0));snap('Start + model');LEFT[0]=1.;RE.run(35);snap('Low spool');LEFT[0]=640.;key(D);snap('Back selected');key(CL);assert top()=='files';ns=[r.text for r in ui.screen.rows];key(*[D]*ns.index('benchy_0.2mm_PLA'));key(CL);RE.run(2);snap('Start, no thumbnail');key(D,CL);RE.run(35)
def job(f,p):
    ps.s.update(state='printing',filename=f+'.gcode',print_duration=p*7200.);sd.s.update(file_size=os.path.getsize('/tmp/e3v3se-ui-test/'+f+'.gcode'),file_position=int(p*os.path.getsize('/tmp/e3v3se-ui-test/'+f+'.gcode')),progress=p);t0=RE.t;RE.run(1.2)
    while ui.lcd.running:RE.run(.05)
    print(f,p,'%.1fs'%(RE.t-t0))
job('thumb3',.0);assert ui.movie[1],ui.movie;snap('0%');job('thumb3',.26);snap('26%');job('thumb3',.6);a=P.i.copy();snap('60%')
C=[[100,.0],[200,.5],[300,1.]];assert [U.time_part(C,p) for p in(0,100,150,250,300,900)]==[0.,0.,.25,.75,1.,1.] and ui.clocks['thumb3.gcode'] and ui._job()[0]==int(100*U.time_part(ui.clocks['thumb3.gcode'],sd.s['file_position']))
key(CL);assert ui.screen.kind=='print';m0=P.n;RE.run(.2);snap('After a click');_f=[]
for _ in range(12):RE.run(1.);_f.append(ui.drawn['caption'])
assert len(set(_f))>=4 and all(_f[k]!=_f[k+2] for k in range(9)),_f;RE.run(20);assert ui.screen.kind=='view'
box=(0,0,240,183 if WIDE else 232);eq=lambda:list(P.i.crop(box).getdata())==list(a.crop(box).getdata())
assert eq(),'incremental and full redraw differ'
key(CL);assert ui.screen.kind=='print';key('up',CL);assert top()=='tune';RE.run(40);assert top()=='tune';key(CL);assert ui.screen.kind=='print'
key(CL);RE.run(40);assert ps.s['state']=='paused' and ui.screen.kind=='print';snap('Paused');key(CL);RE.run(25);assert ui.screen.kind=='view' and eq()
ps.s['state']='cancelled';RE.run(2);job('thumb2',.6);snap('60% (2)');ps.s['state']='cancelled';RE.run(2);job('thumb4',.3);snap('30%')
ts=[]
for m in range(30,60):
    t0=RE.t;job('thumb4',m/100);ts.append(RE.t-t0-1.2)
print('1%% steps: avg %.1fs max %.1fs'%(sum(ts)/30,max(ts)));snap('59%')
b=P.i.copy();ui.show(ui._base_screen());RE.run(15);box=(0,0,320,183) if WIDE else(0,0,240,320);assert list(P.i.crop(box).getdata())==list(b.crop(box).getdata()),'layer steps differ from full redraw'
ps.s['state']='cancelled';RE.run(2);job('thumb1',.5);snap('50%')
ps.s['state']='cancelled';RE.run(2);job('benchy_0.2mm_PLA',.42);snap('No thumbnail');ob['display_status'].message='Layer 12/80';RE.run(2);snap('M117');ob['display_status'].message=None
ps.s['state']='cancelled';RE.run(3)
G.get_int=lambda s,k,d,minval=0,maxval=0:d
G.error=Err
if not WIDE:ui.cmd_ROTATE_TEST(G());RE.run(1);assert P.rot==1;snap('Rotate test');key(CL);RE.run(1);assert P.rot==0 and top()=='main'
eqd=lambda:not ui.lcd.art and ui.lcd.queue is not None
job('thumb3',1.);sd.s['file_size']=0;ps.s['state']='complete';RE.run(8);assert ui.screen.kind=='done';snap('Done + model');key(D);assert ui.screen.kind=='again' and eqd();snap('Done, options');key('up');snap('Print again');key(CL);assert ui.screen.kind=='start' and ui.screen.path=='thumb3.gcode';key(D,CL);key('up','up',CL)
ps.s['state']='standby';RE.run(2);ui.movie=('thumb2.gcode',False);job('thumb2',.3);job('thumb2',.6);snap('Thumb fallback');key(CL);RE.run(1);snap('Fallback, click');ps.s['state']='cancelled';RE.run(2);ui.movie=('thumb2.gcode',False);ui._menu_start('thumb2.gcode');RE.run(8);snap('Fallback, start');ui.Goto_MainMenu();RE.run(1)

# ---- new features ----
ps.s['state']='standby';ex.s.update(temperature=24.,target=0.);RE.run(2)
home(5);snap('Info menu')
go('stats');RE.run(1);snap('Statistics');assert '  128' in ui.screen.lines;key(CL)
go('system');snap('System');key(CL)
import math
ui.history.clear()
for k in range(112):ui.history.append((min(215,24+k*6) if k<60 else 215+3*math.sin(k/3)*(k<75),min(60,23+k*1.1)))
ex.s.update(temperature=215.,target=215.);bed.s.update(temperature=60.,target=60.);RE.run(2)
go('graph');RE.run(9);snap('Temperatures');g1=P.i.crop((0,50,240,196)).copy()
RE.run(30);[RE.run(.05) for _ in range(60) if ui.lcd.art];assert not ui.lcd.art;key(CL);assert top()=='info'
go('graph');a1=None;RE.run(9)
ui.drawn_check=1;b1=P.i.crop((0,53,240,195)).copy();ui.show(ui.screen);RE.run(3.2);assert ui.screen.kind=='graph';key(CL)
go('mesh');RE.run(1);snap('No mesh');key('up');assert ui.screen.sel==0;key(CL);RE.run(1);assert top()=='save',top();snap('Save mesh?');key(CL);assert ui.screen.kind=='mesh'
t0=RE.t
while ui.lcd.running:RE.run(.05)
print('mesh draw %.1fs'%(RE.t-t0));snap('Bed mesh');key(CL)
assert top()=='info'
n0=len(log);home(4);go('spool');RE.run(1);snap('Choose spool')
key(D,D);RE.run(4);snap('Long name scrolls');assert ui.screen.rows[ui.screen.sel].text.startswith('PLA Very')
names=[x.text for x in ui.screen.rows];key(*[D]*(names.index('PLA Sky Blue')-ui.screen.sel));key(CL);RE.run(2);assert SID[0]==3 and ui.spool['id']==3,ui.spool;assert top()=='settings'
gm.s['homing_origin'][2]=0.;go('savez');assert top()=='message';snap('Nothing to save');key(CL)
gm.s['homing_origin'][2]=-.045;go('savez');snap('Save Z offset?');go('savenow');RE.run(.5);assert log[-1]=='SET_GCODE_OFFSET Z=-0.045\nZ_OFFSET_APPLY_PROBE\nSAVE_CONFIG',log[-1]
ui.Goto_MainMenu();ex.s.update(temperature=24.,target=0.);RE.run(1)
home(2);snap('Filament');n1=len(log);go('purge');assert top()=='message';key(CL);go('load');snap('Load: material');go('pla');assert log[-1]=='M104 S200';ex.s['temperature']=120.;RE.run(2);snap('Load: heating')
ex.s['temperature']=199.;RE.run(2);snap('Load: insert');go('continue');RE.run(.5);snap('Load: check');s=log[-1];assert s.count('G1 E25.00 F300')==2 and 'G1 E10.00 F300' in s and s.endswith('M400'),s
go('more');RE.run(.5);assert 'G1 E20.00' in log[-1];go('done');assert log[-1]=='M104 S0' and top()=='main' and ui.screen.sel==2;key(CL)
ex.s.update(target=200.);RE.run(1.2);go('unload');RE.run(1.5);s=log[-1];assert s.count('E-25.00')==2 and 'E-20.00' in s,s;n1=len(log);snap('Unload: done');go('done');assert 'M104 S0' not in log[n1:],'must keep own preheat';ex.s.update(target=0.);RE.run(1);key(CL);go('spool');RE.run(2);go('back');assert top()=='filament';go('back')
# blue spool, layers on the start screen
ui._menu_start('thumb3.gcode');RE.run(8);snap('Spool colour');key(D,D);snap('Layers selected');key(CL);key(*['up']*3);RE.run(5);snap('Scrolling layers');assert ui.screen.scrub==76//2-3
key(CL);snap('Layer menu');go('Pause before layer 36');RE.run(5);assert ui.screen.kind=='start' and ui.screen.scrub is None and list(ui._pauses('thumb3.gcode'))==[35];snap('Start with a pause')
key(CL);key('up','up','up');key(CL);go('done');RE.run(3);ui._toggle_pause('thumb3.gcode',35);assert not ui._pauses('thumb3.gcode')
while ui.screen.sel>1:key('up')
key(CL);assert top()=='files'
# skipping parts
shutil.copy('tests/data/parts.gcode','/tmp/e3v3se-ui-test/parts5.gcode')
EO.s['objects']=[{'name':f'PART_{k}.STL_ID_{k-1}_COPY_0'} for k in range(1,6)]
SID[0]=2;RE.run(35);ex.s.update(temperature=215.,target=215.);job('parts5',.5);assert ui.movie[1].names==[o['name'] for o in EO.s['objects']];RE.run(2);snap('Five parts')
key(CL);key('up');key(CL);assert top()=='tune';key(D);snap('Tune, more rows');go('skip');RE.run(3);assert ui.screen.kind=='skip';snap('Skip: part 1');key(D,D);RE.run(2);snap('Skip: part 3');key(CL);snap('Skip: confirm');go('skip');RE.run(1);assert EO.s['excluded_objects']==['PART_3.STL_ID_2_COPY_0'];assert ui.screen.kind=='print'
key('up',CL);go('skip');key(D,D);RE.run(3);snap('Skip: done');key(CL);assert ui.screen.kind=='skip';key(D,D,D);assert ui.screen.sel==5;key(CL);assert top()=='tune'
go('savez');assert top()=='message';key(CL)
go('back')
key(CL);RE.run(1.5);assert ps.s['state']=='paused';key('up',CL);assert 'filament' in [x.label for x in ui.screen.rows];snap('Tune when paused');go('filament');assert top()=='filament';go('back');assert top()=='tune';go('back')
assert ui.screen.kind=='print';RE.run(400);assert ui.is_dimmed and ui.screen.kind=='print';key(D);assert not ui.is_dimmed;key(CL) if ui.screen.sel==1 else key('up',CL)
RE.run(400);assert ps.s['state']=='printing' and not ui.is_dimmed,'must stay bright while printing'
ps.s['state']='complete';RE.run(3.5);assert ui.screen.kind=='done';key(CL,CL);assert top()=='save',top();snap('Save Z after print');go('later');assert ui.screen.kind=='home'
ps.s['state']='standby';RE.run(2)
# slicer estimate at 0%
shutil.copy('/tmp/e3v3se-ui-test/thumb3.gcode','/tmp/e3v3se-ui-test/t0.gcode');ps.s.update(state='printing',filename='t0.gcode',print_duration=0.);sd.s.update(file_size=9,file_position=0,progress=0.);RE.run(3);assert ui._estimate(0.)[0]=='47m',ui._estimate(0.);ps.s['state']='cancelled';RE.run(2)
# pages of the print view
def frame():
    while ui.lcd.running:RE.run(.05)
    return P.i.copy()
ps.s.update(filament_used=4210.);job('thumb3',.6);RE.run(6);m1=frame();key(D);assert ui.screen.page==1;RE.run(6);frame();snap('Page 2 hundred tiles');key(D);RE.run(6);frame();snap('Page 3 temperatures');key(D);RE.run(1);snap('Page 4 details');key(D);assert ui.screen.page==3
key('up','up','up','up');assert ui.screen.page==0;RE.run(6);m2=frame();box=(0,0,320,183) if WIDE else (0,0,240,298);assert list(m1.crop(box).getdata())==list(m2.crop(box).getdata()),'model page must come back unchanged'
key(D,D);key(CL);assert ui.screen.kind=='print' and ui.screen.page==0;RE.run(6);snap('Buttons from a page');RE.run(20);assert ui.screen.kind=='view'
ps.s['state']='cancelled';RE.run(2)
# getting ready, with a macro that heats to 150, homes, levels and heats to the end
U.LESSONS='/tmp/e3v3se-ui-test-lessons.json';shutil.rmtree(U.LESSONS,ignore_errors=True);os.path.exists(U.LESSONS) and os.unlink(U.LESSONS)
ob['configfile'].s['config']={'gcode_macro START_PRINT':{'gcode':'M140 S60\nM104 S150\nG28\nBED_MESH_CALIBRATE\nM109 S{E}'}}
open('/tmp/e3v3se-ui-test/begin.gcode','w').write(';TYPE:Custom\nSTART_PRINT BED_TEMP=60 EXTRUDER_TEMP=190\n'+open('tests/data/cube.gcode').read())
def start(name=''):
    MESH[0]='old';ex.s.update(temperature=30.,target=150.);bed.s.update(temperature=30.,target=60.);th.s['homed_axes']='xyz'
    ps.s.update(state='printing',filename='begin.gcode',print_duration=0.);sd.s.update(file_size=9,file_position=0,progress=0.);RE.run(3);seen=[];
    def step(n,w):
        for _ in range(n):RE.run(1);seen.append(ui.start.percent)
        frame();snap(w+name)
    ui._note_homing(False);ex.s['temperature']=150.;step(8,'Getting ready');assert not ui.start.done,ui.start.done
    th.s['homed_axes']='xy';ui._note_homing(True);RE.run(1);assert not ui.start.done;th.s['homed_axes']='xyz';ui._note_homing(True);bed.s['temperature']=50.;step(10,'Homed');assert set(ui.start.done)=={'homing'}
    bed.s['temperature']=60.;RE.run(2);MESH[0]=None;RE.run(2)
    for _ in range(12):EV['homing:homing_move_end'](None);RE.run(3);seen.append(ui.start.percent)
    step(1,'Leveling');assert set(ui.start.done)=={'homing','bed'}
    MESH[0]='new';ex.s['target']=190.;step(5,'Leveled');assert 'nozzle' not in ui.start.done
    ex.s['temperature']=189.;step(4,'Ready');assert len(ui.start.done)==4 and seen==sorted(seen) and seen[-1]<=99,seen
    ps.s['print_duration']=2.;RE.run(3);frame();assert ui.start is None and ('block','step','bed') not in ui.drawn;ps.s['state']='cancelled';RE.run(2);return seen
start();snap('First lines');assert set(json.load(open(U.LESSONS)))=={'homing','mesh','bed','nozzle','rest'};start(' again')
# the hundred tiles follow the preparation, then the print
def filled():
    x,y=ui.HUNDRED_AT;return sum(P.i.getpixel((x+16*(n%10)+6,y+16*(9-n//10)+6))==c565(U.ORANGE) for n in range(100))
MESH[0]='old';ex.s.update(temperature=30.,target=150.);bed.s.update(temperature=30.,target=60.)
ps.s.update(state='printing',filename='begin.gcode',print_duration=0.);sd.s.update(file_size=9,file_position=0,progress=0.);RE.run(3);key(D);assert ui.screen.page==1
ex.s['temperature']=150.;ui._note_homing(True);bed.s['temperature']=55.;RE.run(6);frame();assert filled()==ui.start.percent>5,(filled(),ui.start.percent);snap('Tiles, getting ready')
bed.s['temperature']=60.;MESH[0]=None;RE.run(8);frame();assert filled()==ui.start.percent,(filled(),ui.start.percent);snap('Tiles, leveling')
ps.s['print_duration']=2.;RE.run(3);frame();assert ui.start is None and filled()==ui._job()[0];snap('Tiles, first lines');q9=P.i.copy();ui._set_page(1);RE.run(1);frame();assert WIDE is False or list(q9.crop((0,34,320,203)).getdata())==list(P.i.crop((0,34,320,203)).getdata()),'leftovers beside the tiles'
ps.s['state']='cancelled';RE.run(2);ex.s.update(target=0.);bed.s.update(target=0.)
# a low bar across the top must keep its color, also between other commands
RE.run(3)
for r in((0,0,235,20),(1,0,239,10),(0,1,231,10),(0,0,239,39),(0,0,239,40)):
    ui.lcd.draw_rectangle(1,U.ORANGE,*r);RE.run(.1);assert P.i.crop((r[0],r[1],r[2]+1,r[3]+1)).getcolors()==[((r[2]-r[0]+1)*(r[3]-r[1]+1),c565(U.ORANGE))],r
for how in('art','queue'):
    if how=='art':ui.lcd.art.extend([(U.BLACK,(0,0,239,32)),(U.ORANGE,(0,33,239,40))])
    else:ui.lcd.draw_rectangle(1,U.BLACK,0,0,239,32);ui.lcd.draw_rectangle(1,U.ORANGE,0,33,239,40)
    ui.lcd.kick();RE.run(.1);assert P.i.crop((0,0,240,33)).getcolors()==[(240*33,(0,0,0))] and P.i.crop((0,33,240,41)).getcolors()==[(240*8,c565(U.ORANGE))],how
# only for the upright layout: rarely used commands, fast fill by the program itself
if not WIDE:
    ui.cmd_COMMAND_TEST(G());RE.run(3);snap('Command test');key(CL);assert ui.screen.kind=='home' and not ui.lcd.plain
ui.cmd_FONT_TEST(G());RE.run(2);snap('Font test');key(CL);assert ui.screen.kind=='home'
if not WIDE:
    pass
    ui.cmd_SPEED_TEST(G());RE.run(5);assert P.i.crop((0,48,240,248)).getcolors()!=[(48000,c565(U.ORANGE))];RE.run(25);snap('Speed test');assert P.i.crop((0,48,240,248)).getcolors()==[(48000,c565(U.ORANGE))]
    f=b'\xaa\x09'+struct.pack('>H',0x1234)+bytes((1,2,3,4,239,225,1,1))+b'\xcc\x33\xc3\x3c';assert SCRIPT.run(f)[0]==[(1,2,3,4,0x1234),(239,225,1,1,0x1234)]
    assert SCRIPT.run(b'\xaa\x09\x12\x34\xcc\x33\xc3\x3c')[0]==[];print('program lines per rectangle',(SCRIPT.run(f)[1]-SCRIPT.run(b'\xaa\x09\x12\x34\xcc\x33\xc3\x3c')[1])/2)
    key(CL);assert ui.screen.kind=='home'
# link test
n0=len(errs);ui.cmd_LINK_TEST(G());RE.run(6);RE.run(60);assert not ui.lcd.art;snap('Link test');i=P.i
h=H//2;assert i.crop((0,32,240,h)).getcolors()==[(240*(h-32),c565(U.ORANGE))] and i.crop((0,h,240,H-40)).getcolors()==[(240*(H-40-h),(0,0,0))]
key(CL);assert ui.screen.kind=='link' and ui.lcd.pace==.009;RE.run(90);assert not ui.lcd.art;key(CL);assert ui.screen.kind=='home' and ui.lcd.pace==.003
# pause at a layer of the running print
job('thumb3',.3);RE.run(6);key(CL,'up',CL);go('Pause at a layer');RE.run(4);assert ui.screen.kind=='pick';snap('Pick a layer');now=ui.screen.first;key('up');assert ui.screen.scrub==now
key('fast_down','fast_down');RE.run(3);snap('Pause here');key(CL);assert list(ui._pauses('thumb3.gcode'))==[now+20] and ui.screen.kind=='print';snap('Pause marked');RE.run(25);assert ui.screen.kind=='view';frame();snap('Printing with a pause')
sd.cmd_from_sd=True;sd.current_file=O(name='/tmp/e3v3se-ui-test/thumb3.gcode');n1=len(log)
sd.file_position=ui.movie[1].layers[now+20]-10;sd.gcode.run_script('G1 X1');assert log[n1:]==['G1 X1']
sd.file_position+=10;sd.gcode.run_script('G1 X2');assert log[n1:]==['G1 X1','PAUSE'] and sd.next_file_position==sd.file_position
RE.run(3);assert ps.s['state']=='paused' and ui.screen.kind=='print';snap('Paused at the layer');assert ui.drawn['caption'] in('Paused before','Remaining time');ps.s['state']='printing';sd.gcode.run_script('G1 X2');assert log[-1]=='G1 X2';RE.run(2);assert ui.paused_at is None
ps.s['state']='cancelled';RE.run(2)
# a finished print plays once more
ps.s['state']='cancelled';RE.run(2);job('thumb3',.9);RE.run(3);ps.s.update(state='complete');sd.s['file_size']=0;RE.run(1.4);seen=[];assert ui.screen.kind=='view'
for _ in range(60):
    if ui.screen.kind=='done':break
    RE.run(.05)
assert ui.screen.kind=='done'
assert U.without_time('Cube_PLA_12m3s')=='Cube_PLA' and U.without_time('a_4h51m')=='a' and U.without_time('part_v3')=='part_v3' and U.without_time('12m3s')=='12m3s'
for k in range(60):
    RE.run(.1);seen.append(ui.canvas[0] if ui.canvas else None)
    if k in(6,16,26):snap('Replay %d'%k)
steps=[v for v in seen if v is not None and v>=0];assert steps==sorted(steps) and len(set(steps))>=6 and steps[-1]==len(ui.movie[1].frames)-1,steps
z1=P.i.copy();ui.show(ui.screen);ui.screen.replay=False;RE.run(3);assert list(z1.crop((0,60,208,150)).getdata())==list(P.i.crop((0,60,208,150)).getdata());key(CL);assert ui.screen.kind=='again';key(CL);ps.s['state']='cancelled';RE.run(2)
# menu entries after the example of Prusa
ob['temperature_sensor raspberry_pi']=Stat(temperature=51.2);ob['system_stats']=Stat(sysload=.42);ex.s['power']=.31;ex.s['pressure_advance']=.04
ui._menu_info();RE.run(1);go('sensors');RE.run(1);snap('Sensors');assert any('raspberry pi' in l and '51' in l for l in ui.screen.lines) and any('31%' in l for l in ui.screen.lines),ui.screen.lines
key(CL);assert top()=='info';ui._menu_settings();go('restart');RE.run(1);snap('Restart');assert log[-1]!='FIRMWARE_RESTART';go('back');assert top()=='settings' and log[-1]!='FIRMWARE_RESTART'
go('restart','Restart now');RE.run(1);assert log[-1]=='FIRMWARE_RESTART'
ps.s['state']='printing';RE.run(2);ui._ask_restart();RE.run(1);assert top()=='message';key(CL);ui._menu_tune();RE.run(1);go('Pressure adv.');key('up');key(CL);assert log[-1]=='SET_PRESSURE_ADVANCE ADVANCE=0.039',log[-1]
snap('Pressure advance');ps.s['state']='cancelled';RE.run(2);ui._menu_heat();RE.run(1);go('fan');key('fast_down');key(CL);assert log[-1].startswith('M106 S'),log[-1];snap('Fan');ui.Goto_MainMenu();RE.run(1)
# after the start the model stays in place and only loses its color, from the top
def begin():
    ps.s.update(state='printing',filename=NAME,print_duration=0.);sd.s.update(file_size=9,file_position=0,progress=0.,is_active=True)
shutil.copy('tests/data/cube.gcode','/tmp/e3v3se-ui-test/tiny.gcode')
for NAME in('thumb3.gcode','tiny.gcode'):
    ui.movie=(None,None);ui._menu_start(NAME);RE.run(8);assert ui.drawn['bed'][0]=='movie';full=P.i.convert('RGB').copy()
    real_run=G.run_script;G.run_script=lambda s,x:(log.append(x),begin());ui.key_event(CL,RE.t);frames=[]
    for k in range(60):RE.run(.05);frames.append(P.i.convert('RGB').copy())
    G.run_script=real_run;assert ui.screen.kind=='view';snap('Started '+NAME);grey=frames[-1];box=(0,20,320,150) if WIDE else(0,100,208,200)
    if WIDE:
        a,b=full.crop(box).load(),grey.crop(box).load();mixed=0
        for f in frames:
            c=f.crop(box).load();rows=[]
            for y in range(130):
                diff=[x for x in range(320) if a[x,y]!=b[x,y]]
                assert all(c[x,y] in(a[x,y],b[x,y]) for x in range(320)),'model redrawn'
                if diff:rows.append(sum(c[x,y]==b[x,y] for x in diff)/len(diff))
            if 0<sum(rows)<len(rows):
                mixed+=1;edge=[n for n,v in enumerate(rows) if v<1][0];assert not any(rows[edge+8:]),rows
        assert mixed>=12,(NAME,mixed)
    ps.s['state']='cancelled';sd.s['is_active']=False;RE.run(2)
# without animations, and with a knob that is faster than they are
for on in(False,True):
    ui.animations=on;ui.movie=(None,None);ui._menu_start('thumb3.gcode')
    for _ in range(400):
        RE.run(.01)
        if ui.canvas and ui.canvas[0] is not None and ui.screen.kind=='start' and (ui.wipe or not on):break
    if on:RE.run(.1);assert ui.wipe;ui.key_event(D,RE.t);t0=RE.t
    while on and ui.wipe:RE.run(.02);assert RE.t<t0+3
    if on:print('stopped after %.2fs'%(RE.t-t0));assert RE.t-t0<1.5
    RE.run(2);assert ui.canvas[0]==len(ui.movie[1].frames)-1 and not ui.wipe
    still=P.i.crop((0,60,208,150)).copy();ui.drawn={};ui.show(ui.screen);RE.run(4);assert list(still.getdata())==list(P.i.crop((0,60,208,150)).getdata());ui.Goto_MainMenu();RE.run(1)
# loading: the cube follows the number that the renderer leaves
real=U.make_movie;part='/tmp/e3v3se-ui-part';go_on=[0]
def slow(source,options,started):
    started(part);threading.current_thread().keep=1
    while not go_on[0]:threading.Event().wait(.002)
    return real(source,options)
shutil.copy('tests/data/cube.gcode','/tmp/e3v3se-ui-test/slow.gcode');U.make_movie=slow;ui.movie=(None,None);open(part,'w').write('0');ui._menu_start('slow.gcode');RE.run(.5);fills=[]
for v in(5,40,75):
    open(part,'w').write(str(v));RE.run(1.1);snap(f'Loading {v}%');assert ui.drawn.get('percent')==v,(v,ui.drawn);fills.append(ui.drawn['model'])
assert fills==sorted(set(fills));go_on[0]=1
for _ in range(1500):
    RE.run(.05);threading.Event().wait(.02)
    if ui.movie[0]:break
RE.run(3);assert ui.movie[1],ui.movie
assert ui.drawn['bed'][0]=='movie';U.make_movie=real;ui.Goto_MainMenu();RE.run(1)
# close view of a small model
shutil.copy('tests/data/cube.gcode','/tmp/e3v3se-ui-test/cube.gcode');sizes=[]
def seams(top):
    m=ui.movie[1]
    if not m.grid:return
    W,ox,oy=m.grid;oy+=ui._stage_shift()
    top=ui._stage_top()
    for y in range(top,m.height):
        for x in range(m.width):
            if ui.canvas[1][(y-ui._stage_shift())*m.width+x]!=U.BED_VALUE:continue
            c=(x-ox-2*(y-oy))%W<2 or (x-ox+2*(y-oy)+1)%W<2;assert P.i.getpixel((x,y))==c565(U.GRID_COLOR if c else U.BED_COLOR),(x,y,P.i.getpixel((x,y)),m.grid)
ui._menu_start('cube.gcode');RE.run(8);frame();seams(49);snap('Small model start');ui.Goto_MainMenu();RE.run(1)
for m in(8,50,80):
    job('cube',m/100);RE.run(5);frame();seams(0);snap(f'Small model {m}%')
def drawing():
    """Seconds until the model is complete, seconds for its rectangles, messages."""
    t0=RE.t
    while not ui.lcd.art:RE.run(.002);assert RE.t<t0+5
    t1,n1=RE.t,P.n
    while ui.lcd.art:RE.run(.002)
    return RE.t-t0,RE.t-t1,P.n-n1
assert ui.movie[1].zoomed==(os.environ.get('ZOOM')!='1');job('cube',.81);RE.run(3);n0=os.path.getsize('/tmp/e3v3se-ui-test/cube.gcode');sd.s.update(file_position=int(.83*n0),progress=.83);print('next layer: model drawn in %.2fs, %d messages'%drawing()[1:])
z1=frame();ui.drawn={};ui.show(ui._base_screen());print('close view: done after %.2fs, model drawn in %.2fs, %d messages'%drawing());RE.run(3);z2=frame();assert list(z1.crop((0,0,208,150)).getdata())==list(z2.crop((0,0,208,150)).getdata())
ps.s['state']='cancelled';RE.run(2)
RE.run(400);assert ui.is_dimmed and ui.screen.kind=='saver';snap('Screensaver');key(D);assert ui.screen.kind=='home';RE.run(400);key(CL);assert ui.screen.kind=='home';RE.run(400);ps.s['state']='printing';RE.run(2);assert ui.screen.kind=='view' and not ui.is_dimmed;ps.s['state']='cancelled';RE.run(2);n=P.n
n=P.n;RE.run(20);print('idle frames in 20s',P.n-n)
q=RE.t;ui.Goto_MainMenu();
while ui.lcd.running:RE.run(.01)
print('full home redraw %.2fs'%(RE.t-q),'peak buffer',round(ui.lcd.serial.peak),'errors',len(errs),errs[:3])
assert not errs,errs
OUT=f'build/screens-{ACC}'+'-sideways'*WIDE;shutil.rmtree(OUT,ignore_errors=True);os.makedirs(OUT)
for n,(name,i) in enumerate(shots):i.save('%s/%02d %s.png'%(OUT,n,re.sub(r'[^A-Za-z0-9 %-]','',name)))
print(len(shots),'screens OK')
