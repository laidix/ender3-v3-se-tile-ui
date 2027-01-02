"""Run the real module against a fake printer and an emulated display.

The emulator decodes the bytes the module sends and uses the pictures of the
built firmware. Environment: TJC_TOOLS, KLIPPER (checkout of the display fork),
ACCENT (orange or green). Run tools/build.py with a stock file first.
Screenshots end up in build/screens-<accent>/.
"""
import math,threading,http.server,json,sys,os,heapq,struct,subprocess,shutil,time as T
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));os.chdir(ROOT)
R=os.environ['TJC_TOOLS'];K=os.environ['KLIPPER']+'/klippy'
[(os.path.lexists(K+'/extras/'+n) and os.unlink(K+'/extras/'+n),os.symlink(os.path.abspath('klipper/'+n),K+'/extras/'+n)) for n in('e3v3se_ui.py','e3v3se_layers.py')];sys.path[:0]=[K,R]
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
def needs(f):
    """Seconds that a real display needs, measured on one with SCREEN_TIMING."""
    if f[1]==0x98:font=FONTS[f[8]];t=f[13:];return .002+5.5e-4*len(t)+2.05e-6*font.height*sum(font.glyphs[c-32][1] for c in t)
    if f[1]==0x5B:x0,y0,x1,y1=struct.unpack('>4H',f[2:10]);return .002+2.4e-7*(x1-x0+1)*(y1-y0+1)
    if f[1]==0x09:return .002+3.8e-4*((len(f)-4)//4)+2.4e-7*sum(f[n+2]*f[n+3] for n in range(4,len(f)-3,4))
    return .005 if f[1]==0x97 else .001
TICK=[0];WAIT=[];DONE=[0.];FULL=[0]
def overflow(f):
    while WAIT and WAIT[0][0]<=RE.t:WAIT.pop(0)
    here=RE.t+(len(f)+4)/11520;start=DONE[0] if DONE[0]>=here else math.ceil(here/TICK[0])*TICK[0] if TICK[0] else here;DONE[0]=start+needs(f)
    if f[1]==0:
        h=RE.register_timer(None,math.ceil((DONE[0]+.0016)/.002)*.002);h.append('once');h[1]=lambda t:[c(b'\xaa\x00OK_V1.5') for c in Br.calls] and 9e15 or 9e15
    WAIT.append((start,len(f)+4));FULL[0]=max(FULL[0],sum(n for _,n in WAIT));assert FULL[0]<=250,'memory of the display is full'
class Panel:
    def __init__(s):s.i=Image.new('RGB',(W,H),(90,0,90));s.d=ImageDraw.Draw(s.i);s.b=b'';s.n=0
    def feed(s,b):
        s.b+=bytes(b)
        while b'\xcc\x33\xc3\x3c' in s.b:
            f,s.b=s.b.split(b'\xcc\x33\xc3\x3c',1);assert f[0]==0xAA,f;overflow(f);s.cmd(f[1:]);s.n+=1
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
            see=f[6]&0x40
            for ch,g in zip(t,G):
                if see: # drawn once, then kept
                    kept=GLYPHS.get((f[7],ch,fg,bg))
                    if kept is None:
                        kept=GLYPHS[f[7],ch,fg,bg]=Image.new('RGB',(g[1],font.height));kept.putdata([tuple((q*(8-v)+p*v)//8 for p,q in zip(a,b)) for v in tjc_fonts.unpack(g[3])[:g[1]*font.height]])
                    s.i.paste(kept,(x,y));x+=g[1];continue
                for k,v in enumerate(tjc_fonts.unpack(g[3])[:g[1]*font.height]):s.i.putpixel((x+k%g[1],y+k//g[1]),tuple((q*(8-v)+p*v)//8 for p,q in zip(a,b if see else s.i.getpixel((x+k%g[1],y+k//g[1])))))
                x+=g[1]
        elif o in(0x5F,):pass
        elif o: raise Exception(hex(o))
P=Panel();GLYPHS={}
class HS(http.server.BaseHTTPRequestHandler):
    def log_message(s,*a):pass
    def out(s,o):
        b=json.dumps({'result':o}).encode();s.send_response(200);s.send_header('Content-Length',str(len(b)));s.end_headers();s.wfile.write(b)
    def do_GET(s):
        if s.path=='/server/history/totals':return s.out({'job_totals':{'total_jobs':128,'total_time':9e5,'total_print_time':734400.,'total_filament_used':912345.,'longest_job':9e4,'longest_print':61200.}})
        if s.path.startswith('/server/history/list?'):return s.out({'count':1,'jobs':[{'filename':'parts/gear.gcode','status':'completed'}]})
        assert s.path=='/server/spoolman/status';s.out({'spoolman_connected':True,'pending_reports':[],'spool_id':SID[0]})
    def do_POST(s):
        q=json.loads(s.rfile.read(int(s.headers['Content-Length'])))
        if s.path=='/server/spoolman/spool_id':SID[0]=q['spool_id'];return s.out(q)
        if q=={'request_method':'GET','path':'/v1/spool'}:return s.out(SP)
        assert q=={'request_method':'GET','path':'/v1/spool/%d'%SID[0]};s.out(dict(SP[SID[0]-1],remaining_weight=LEFT[0]))
LEFT=[640.4];SID=[2]
SP=[{'id':n+1,'remaining_weight':w,'filament':{'name':a,'material':m,'color_hex':c}} for n,(a,m,c,w) in enumerate([('Signal Red','PETG','D21E1E',812.),('Galaxy Black','PLA',None,640.4),('Sky Blue','PLA','2F8FE0',233.),('Jet Black','PETG','101010',950.),('Very long filament name here','PLA','F2F2F2',55.)])]
hs=http.server.HTTPServer(('127.0.0.1',7199),HS);ht=threading.Thread(target=hs.serve_forever,daemon=True);ht.keep=1;ht.start()
import operator;FIRST=operator.itemgetter(0)
class Reactor:
    NOW=0.;NEVER=9e15
    def __init__(s):s.t=9000.;s.tm=[]
    def monotonic(s):return s.t
    def pause(s,t):s.run(max(1e-4,t-s.t))
    def register_timer(s,cb,w=9e15):h=[w,cb];s.tm.append(h);return h
    def update_timer(s,h,w):h[0]=w
    def register_callback(s,cb,w=0.):
        def one(e):cb(e);return s.NEVER
        s.register_timer(one,w).append('once')
    register_async_callback=register_callback
    def mutex(s):return None
    def run(s,d):
        end=s.t+d
        while 1:
            for th in threading.enumerate():
                while th is not threading.main_thread() and not getattr(th,'keep',0) and th.is_alive():th.join(.01)
            h=min(s.tm,key=FIRST)
            if h[0]>end:break
            s.t=max(s.t,h[0]);h[0]=s.NEVER;w=h[1](s.t)
            if h[0]==s.NEVER:h[0]=w if w is not None else s.NEVER
            if len(h)>2:s.tm=[q for q in s.tm if q is not h]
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
DOWN=[]
class G:
    def request_restart(s,how):DOWN.append((how,RE.t))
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
    calls=[]
    def register_callback(s,c):s.calls.append(c)
    def write(s,b):
        # Klipper takes 59 bytes at once, 4 of them are its own. More would block it for ever
        assert len(b)<=55,('message too long for Klipper',len(b),bytes(b))
        s.level=max(0,s.level-(RE.t-s.t)*11520);s.t=RE.t;s.level+=len(b);s.peak=max(s.peak,s.level);assert s.level<=192;P.feed(b)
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
    def invoke_shutdown(s,why):DOWN.append(('shutdown',RE.t))
class C:
    def __init__(s,n='e3v3se_ui',v={}):s.n=n;s.v=v
    def get_printer(s):return Pr()
    def get_name(s):return s.n
    def getboolean(s,k,d=None):return d
    def get(s,k,d=None):return LANG if k=='ui_language' else 'http://127.0.0.1:7199' if k=='moonraker_url' else s.v.get(k,d)
    def getint(s,k,d=None,minval=None):return d
    def getchoice(s,k,ch,d=None):return ch[os.environ.get('LAYOUT',d)] if k=='layout' else ch[ACC]
    def getfloat(s,k,d=None,above=None,minval=None):return float(os.environ.get('ZOOM',d)) if k=='model_zoom' else d
    def getintlist(s,k,d=None,count=None):return (250,70) if k=='preheat_nylon' else d
    def get_prefix_options(s,p):return ['preheat_nylon']
    def getsection(s,n):return O(getfloat=lambda k,d,note_valid=0:{'position_min':-3.,'position_max':250.}[k])
import extras.e3v3se_ui as U
# UI_LANG runs everything in another language and looks for texts that are cut off
LANG=os.environ.get('UI_LANG','en');TR=lambda text:U.tr(text);CUTS={}
_fit,_question=U.fit,U.E3v3seUI._draw_question
def fit(text,font,width):
    out=_fit(text,font,width)
    if out!=U.ui_text(text):CUTS[U.ui_text(text)]=out
    return out
def question(s,q):
    _question(s,q);shown=''.join(s.drawn[k][0] for k in sorted((k for k in s.drawn if isinstance(k,tuple) and k[0]=='line')))
    lines=[U.tr(l) for l in(q.lines[1:] if q.title=='wait' else q.lines)];want=''.join(U.ui_text(l) for l in lines)
    if shown.replace(' ','')!=want.replace(' ',''):CUTS[want]=shown
U.fit=fit;U.E3v3seUI._draw_question=question
U.SETTINGS='/tmp/e3v3se-ui-test-settings.json';os.path.exists(U.SETTINGS) and os.unlink(U.SETTINGS);MAKE=lambda c=C:U.load_config(c());ui=MAKE();shots=[];ui.beeper=O(play=lambda lengths,wait=True:None)
def snap(n):shots.append((n,P.i.copy()))
def film(name,seconds,each=.03):
    out=[]
    for k in range(int(seconds/each)):RE.run(each);out.append(P.i.convert('RGB'))
    if os.environ.get('FILM'):
        os.makedirs('/tmp/film',exist_ok=True)
        for k,i in enumerate(out):i.save(f'/tmp/film/{name}-{"wide" if WIDE else "up"}-{k:03d}.png')
    return out
def rest():
    while ui.lcd.running or ui.drawn.get('pictured') is False or ui.screen.shown!=ui.screen.part and ui.screen.shown is not None or len(set(ui.drawn.get('frame') or [0]))>1:RE.run(.05)
    return P.i.copy()
def same(what=''):
    """What was changed step by step looks like the same screen drawn at once."""
    for _ in range(4): # a number may have changed in between
        a,m=rest(),ui.marquee;ui.canvas=None;old,ui.screen=ui.screen,U.Screen('home','main','home');ui.show(old);RE.run(.02);ui.marquee=m;b=rest()
        if list(a.getdata())==list(b.getdata()):return
    a.save('/tmp/a.png');b.save('/tmp/b.png');assert False,(what,ui.screen.kind,ui.screen.title)
def key(*ks,w=.4):
    for k in ks:ui.key_event(k,RE.t);RE.run(w)
D='down';CL='click'
def top():return ui.screen.title
def go(*labels):
    for l in labels:
        rows=ui.screen.rows;n=[l in(x.label,x.text) or TR(l)==x.text for x in rows].index(True)
        while ui.screen.sel<n:key(D,w=.1)
        while ui.screen.sel>n:key('up',w=.1)
        RE.run(.4);key(CL)
def pick(name):
    n=[r.text for r in ui.screen.rows].index(name);key(*[D if n>ui.screen.sel else 'up']*abs(n-ui.screen.sel),w=.1);RE.run(.5);key(CL)
tb={}
# the start-up picture turns into the main screen, no tile goes black in between
P.i=Image.open(IM[0]).convert('RGB');P.d=ImageDraw.Draw(P.i);assert P.i.size==(W,H);snap('Start-up')
ui.handle_ready();F=[P.i.copy()]
for k in range(400):RE.run(.01);F.append(P.i.copy())
for name,x,y in U.TILES[ui.LAYOUT]:
    w,h=U.SIZES[ui.LAYOUT][name];q=(x+12,y+h//2);want=F[0].getpixel(q);assert max(want)>=36 and all(max(abs(a-b) for a,b in zip(i.getpixel(q),want))<=8 for i in F),(name,want)
F=[i for i,j in zip(F[1:],F) if i.tobytes()!=j.tobytes()]
if os.environ.get('FILM'):os.makedirs('/tmp/film',exist_ok=True);[i.save(f'/tmp/film/boot-{"wide" if WIDE else "up"}-{k:03d}.png') for k,i in enumerate(F)]
RE.run(5);assert ui.screen.kind=='home' and not ui.is_dimmed,(ui.screen.kind,'right after the start');snap('Home');same('start')
# the tiles appear one after another, also after a restart of Klipper from another screen
def filled(i):
    out=[]
    for name,x,y in U.TILES[ui.LAYOUT][1:]:
        w,h=U.SIZES[ui.LAYOUT][name];out.append(len(set(i.crop((x+8,y+8,x+w-8,y+h-8)).getdata()))>1)
    return out
def again():ui._menu_control();RE.run(1);ui.shown_once=False;ui.Goto_MainMenu()
again();t0=RE.t;seen=[]
while RE.t<t0+1.2:
    RE.run(.01);n=sum(filled(P.i))
    if RE.t>t0+.08 and (not seen or seen[-1][0]!=n):seen.append((n,round(RE.t-t0,2)))
    if RE.t-t0>.1 and RE.t-t0<.11:snap('Tiles appear')
print('tiles',seen);assert [n for n,_ in seen]==[0,1,2,3,4,5] and .5<seen[-1][1]<.8,seen;same('tiles')
again();RE.run(.2);ui.key_event(D,RE.t);RE.run(.15);assert all(filled(P.i)) and ui.screen.sel==1;same('knob while tiles appear')
ui.settings['moves']=False;again();RE.run(.2);assert all(filled(P.i));ui.settings['moves']=True
again();RE.run(.15);ui._menu_control();RE.run(1);same('left while tiles appear');ui.Goto_MainMenu();RE.run(1);same('back')
assert ui.last_print=='parts/gear.gcode' and ui.drawn['note'][0]==TR('Last: %s')%'gear',ui.drawn['note']
key(CL);rest();snap('Files');same('files');assert top()=='files' and [r.path for r in ui.screen.rows].index('parts/gear.gcode')==ui.screen.sel==1 and ui.drawn['fact'][0]=='2 h 22 min',ui.drawn['fact']
# the preview waits for the knob, and one that is not finished makes room at once
names=[r.text for r in ui.screen.rows];key(*['up','up']);assert ui.drawn['fact'][0]==U.wrap(TR('No model selected'),'small',106 if WIDE else 216)[0];snap('Files: back');same('back')
for k in(1,2,3,4):
    n=names.index('thumb%d'%k);ui.screen.sel=n;ui._turn(0,False);RE.run(.2);assert not ui.lcd.art and not ui.drawn['pictured'];t0=RE.t;rest();print('preview %d after %.2fs'%(k,RE.t-t0+.2));snap('Files: thumb%d'%k);same('preview')
    ui.briefs.clear();same('preview, read again')
ui.screen.sel=names.index('thumb3');ui._turn(0,False);RE.run(.2);ui._turn(-1,False);RE.run(.45);assert ui.lcd.art;key(D);same('preview, broken off')
key(*['up']*20,w=.05);key(D)
key(*[D]*9);snap('Files scrolled');pick('parts');assert ui.subdir=='parts/' and ui.screen.sel==1;rest();snap('Subfolder');key('up',CL);assert ui.subdir=='' and ui.screen.rows[ui.screen.sel].text=='parts';rest();snap('Files: folder')
pick('bracket_v2_PLA');snap('Start print')
key(D,D,CL);assert ui.screen.rows[ui.screen.sel].text=='bracket_v2_PLA';go('back');assert top()=='main'
def home(n):
    ui.Goto_MainMenu();RE.run(.5);assert ui.screen.kind=='home',ui.screen.kind;key(*[D]*n,w=.1);key(CL)
key(D);snap('Home: preheat');key(D);snap('Home: filament');key('up','up')
home(1);key(D);snap('Preheat');key(CL);assert ex.s['target']==200 and bed.s['target']==60,log;go('back');assert ui.screen.sel==1
home(3);snap('Control');go('heat');key(D,CL,'fast_down',D);snap('Editing nozzle');key(CL);assert ex.s['target']==211,ex.s;go('back');assert top()=='control' and ui.screen.sel==2
go('axis');key(D,D,CL,D,CL);snap('Not homed');assert top()=='message';key(CL);assert top()=='move'
key('up',CL);assert log[-1]=='G28';RE.run(1);assert top()=='move'
key(D,CL,'fast_down',CL);snap('Move');assert 'G1 X120.00 F5000' in log[-1]
key(D,D,D,CL,D,CL);assert top()=='message';key(CL)
go('back');keep=ui.custom_macros[:]
for n in range(30,46):
    ui.custom_macros[:]=[{'label':'M'*n,'gcode':'M84'}];home(5);RE.run(.3);assert not errs,(n,errs)
ui.custom_macros[:]=[{'label':'Load filament','gcode':''},{'label':'Clean the nozzle','gcode':''},{'label':'Bed mesh all','gcode':''}];home(5);RE.run(.5);snap('Home: long macros');same('long macros');assert not errs,errs
ui.custom_macros[:]=[];home(5);snap('No macros');key(CL);assert top()=='main' and ui.screen.sel==5
C1=C('e3v3se_display MACRO1',{'gcode':'LOAD_FILAMENT','label':'Load filament'});ED.load_config_prefix(C1);ED.load_config_prefix(C('e3v3se_display MACRO2',{'gcode':'BAD','label':'Clean nozzle'}))
home(5);key(D);snap('Macros');key(CL);assert log[-1]=='LOAD_FILAMENT';key(D,CL);snap('Error');key(CL,'up','up',CL);assert top()=='main' and ui.screen.sel==5;snap('Home: macros')
home(4);key(D);snap('Settings');key(CL,'fast_down','fast_down','up',CL);assert abs(gm.s['homing_origin'][2]-(-0.02))<1e-6,gm.s
home(4);key(*[D]*6,w=.1);RE.run(1);snap('Settings, info');key(CL);snap('Info');key(CL);assert top()=='settings' and ui.screen.sel==6
ob['gcode'].run_script('SDCARD_PRINT_FILE');ex.s.update(temperature=215.,target=215.);bed.s.update(temperature=60.,target=60.)
RE.run(2);sd.s['progress']=.42;ps.s['print_duration']=58*60.;RE.run(2);assert ui.screen.kind=='view';snap('Printing');key(CL);assert ui.screen.kind=='print'
key('up',CL,D);snap('Tune');key(CL,*[D]*5);key(CL);assert log[-1]=='M220 S105'
key('up',CL);key(CL);RE.run(1.5);snap('Paused');key(CL);RE.run(1.5);assert ps.s['state']=='printing'
key(D,CL);snap('Stop print');key(CL);assert top()=='printing'
sd.s['progress']=1.;RE.run(2);sd.s['file_size']=0;ps.s['state']='complete';RE.run(3.5);rest();snap('Print done');same('done');assert ui.screen.sel==1;key(CL);assert ui.screen.kind=='home'
ps.s['state']='printing';RE.run(2);key(CL,D,CL,D,CL);RE.run(2);assert ps.s['state']=='cancelled' and top()=='main'
mp.status={'is_active':True,'z_position':5.};RE.run(2);key(D);assert log[-1]=='TESTZ Z=-1.0';key(CL);snap('Z calibration');key('long_click');mp.status={'is_active':False};RE.run(2)
assert log.count('ACCEPT')==1
key(CL);pick('thumb3');t0=RE.t
while ui.lcd.running:RE.run(.05)
print('start screen draw %.1fs'%(RE.t-t0));snap('Start + model');LEFT[0]=1.;RE.run(35);snap('Low spool');LEFT[0]=640.;key(D,D);snap('Back selected');same();key(CL);assert top()=='files';pick('benchy_0.2mm_PLA');RE.run(2);snap('Start, no thumbnail');key(D,D,CL);RE.run(35)
def job(f,p):
    ps.s.update(state='printing',filename=f+'.gcode',print_duration=p*7200.);sd.s.update(file_size=os.path.getsize('/tmp/e3v3se-ui-test/'+f+'.gcode'),file_position=int(p*os.path.getsize('/tmp/e3v3se-ui-test/'+f+'.gcode')),progress=p);t0=RE.t;RE.run(1.2)
    while ui.lcd.running:RE.run(.05)
    print(f,p,'%.1fs'%(RE.t-t0))
job('thumb3',.0);assert ui.movie[1],ui.movie;snap('0%');job('thumb3',.26);snap('26%');job('thumb3',.6);a=P.i.copy();snap('60%')
C=[[100,.0],[200,.5],[300,1.]];assert [U.time_part(C,p) for p in(0,100,150,250,300,900)]==[0.,0.,.25,.75,1.,1.] and ui.clocks['thumb3.gcode'] and ui._job()[0]==int(100*U.time_part(ui.clocks['thumb3.gcode'],sd.s['file_position']))
same('60%')
# nobody touches the knob: the time left in large digits
RE.run(280);assert ui.screen.kind=='view';RE.run(30);assert ui.screen.kind=='timeleft' and not ui.is_dimmed,ui.screen.kind;snap('Time left');same('time left')
for t in(.62,.9,.985):
    ps.s['print_duration']=t*7200;sd.s.update(progress=t,file_position=int(t*sd.s['file_size']));RE.run(3);snap('Time left %d'%(t*100));same('time left %s'%t)
_left=ui._seconds_left
for v in(None,45,600,3599,3600,35990,36000,360000):ui._seconds_left=lambda e,v=v:v;RE.run(2);snap('Time left: %s'%v);same('left %s'%v)
ui._seconds_left=_left;key(D);assert ui.screen.kind=='view' and ui.screen.page==0;RE.run(305);assert ui.screen.kind=='timeleft';ps.s['state']='paused';RE.run(2);assert ui.screen.kind=='print';ps.s['state']='printing';RE.run(2)
ui.Goto_MainMenu();RE.run(305);assert ui.screen.kind=='timeleft';ui.show_popup('Test');RE.run(1);key(CL);RE.run(2);assert ui.screen.kind=='view',ui.screen.kind
ui.settings['left']=False;RE.run(320);assert ui.screen.kind=='view';ui.settings['left']=True;ui._wake();job('thumb3',.6)
key(CL);assert ui.screen.kind=='print';RE.run(.2);snap('After a click');same();RE.run(20);assert ui.screen.kind=='view';same('back')
key(CL);assert ui.screen.kind=='print';key('up',CL);assert top()=='tune';RE.run(40);assert top()=='tune';same();key(CL);assert ui.screen.kind=='print'
key(CL);RE.run(40);assert ps.s['state']=='paused' and ui.screen.kind=='print';snap('Paused');key(CL);RE.run(25);assert ui.screen.kind=='view';same()
ps.s['state']='cancelled';RE.run(2);job('thumb2',.6);snap('60% (2)');ps.s['state']='cancelled';RE.run(2);job('thumb4',.3);snap('30%')
ts=[]
for m in range(30,60):
    t0=RE.t;job('thumb4',m/100);ts.append(RE.t-t0-1.2)
print('1%% steps: avg %.1fs max %.1fs'%(sum(ts)/30,max(ts)));snap('59%')
same('layer steps')
ps.s['state']='cancelled';RE.run(2);job('thumb1',.5);snap('50%')
ps.s['state']='cancelled';RE.run(2);job('benchy_0.2mm_PLA',.42);snap('No thumbnail');ob['display_status'].message='Layer 12/80';RE.run(2);snap('M117');ob['display_status'].message=None
ps.s['state']='cancelled';RE.run(3)
G.get_int=lambda s,k,d,minval=0,maxval=0:d
G.error=Err
if not WIDE:ui.cmd_ROTATE_TEST(G());RE.run(1);assert P.rot==1;snap('Rotate test');key(CL);RE.run(1);assert P.rot==0 and top()=='main'
job('thumb3',1.);sd.s['file_size']=0;ps.s['state']='complete';RE.run(8);assert ui.screen.kind=='done' and ui.screen.sel==1;snap('Done');same();key('up');rest();same();snap('Print again');key(CL);assert ui.screen.kind=='start' and ui.screen.path=='thumb3.gcode';key(D,D,CL);go('back')
ps.s['state']='standby';RE.run(2);ui.movie=('thumb2.gcode',False);job('thumb2',.3);job('thumb2',.6);snap('Thumb fallback');key(CL);RE.run(1);snap('Fallback, click');ps.s['state']='cancelled';RE.run(2);ui.movie=('thumb2.gcode',False);ui._menu_start('thumb2.gcode');RE.run(8);snap('Fallback, start');ui.Goto_MainMenu();RE.run(1)

# ---- new features ----
ps.s['state']='standby';ex.s.update(temperature=24.,target=0.);RE.run(2)
home(4);go('info');snap('Info menu')
go('stats');RE.run(1);snap('Statistics');assert (TR('Prints'),'128') in ui.screen.facts;key(CL)
go('system');snap('System');key(CL)
import math
ui.history.clear()
for k in range(112):ui.history.append((min(215,24+k*6) if k<60 else 215+3*math.sin(k/3)*(k<75),min(60,23+k*1.1)))
ex.s.update(temperature=215.,target=215.);bed.s.update(temperature=60.,target=60.);RE.run(2)
go('graph');RE.run(9);snap('Temperatures');
RE.run(30);[RE.run(.05) for _ in range(60) if ui.lcd.art];assert not ui.lcd.art;key(CL);assert top()=='info'
go('graph');RE.run(9);same();key(CL)
go('mesh');RE.run(1);snap('No mesh');key('up');assert ui.screen.sel==0;key(CL);RE.run(1);assert top()=='save',top();snap('Save mesh?');key(CL);assert ui.screen.kind=='mesh'
t0=RE.t
while ui.lcd.running:RE.run(.05)
print('mesh draw %.1fs'%(RE.t-t0));snap('Bed mesh');same();key(CL)
assert top()=='info'
n0=len(log);home(4);go('spool');RE.run(1);snap('Choose spool')
key(D,D);RE.run(4);snap('Long name scrolls');assert ui.screen.rows[ui.screen.sel].text.startswith('PLA Very')
names=[x.text for x in ui.screen.rows];key(*[D]*(names.index('PLA Sky Blue')-ui.screen.sel));key(CL);RE.run(2);assert SID[0]==3 and ui.spool['id']==3,ui.spool;assert top()=='settings'
gm.s['homing_origin'][2]=0.;go('savez');assert top()=='message';snap('Nothing to save');key(CL)
gm.s['homing_origin'][2]=-.045;go('savez');snap('Save Z offset?');go('savenow');RE.run(.5);assert log[-1]=='SET_GCODE_OFFSET Z=-0.045\nZ_OFFSET_APPLY_PROBE\nSAVE_CONFIG',log[-1]
ui.Goto_MainMenu();ex.s.update(temperature=24.,target=0.);RE.run(1)
home(2);snap('Filament');n1=len(log);go('purge');assert top()=='message';key(CL);go('load');snap('Load: material');go('PLA');assert log[-1]=='M104 S200';ex.s['temperature']=120.;RE.run(2);snap('Load: heating')
ex.s['temperature']=199.;RE.run(2);snap('Load: insert');go('continue');s=log[-1];RE.run(14);snap('Load: check');assert s.count('G1 E25.00 F300')==2 and 'G1 E10.00 F300' in s and s.endswith('M400'),s
go('more');assert 'G1 E20.00' in log[-1];RE.run(.5);go('done');assert log[-1]=='M104 S0' and top()=='main' and ui.screen.sel==2;key(CL)
ex.s.update(target=200.);RE.run(1.2);go('unload');RE.run(1.5);s=log[-1];assert s.count('E-25.00')==2 and 'E-20.00' in s,s;n1=len(log);snap('Unload: done');go('done');assert 'M104 S0' not in log[n1:],'must keep own preheat';ex.s.update(target=0.);RE.run(1);key(CL);go('spool');RE.run(2);go('back');assert top()=='filament';go('back')
# change of the filament: one bar for all steps, that never goes back
def bar():
    rest()
    x=16;y=ui.drawn['part y']+3;return sum(P.i.getpixel((k,y))==c565(U.ORANGE) for k in range(x,W-16))
BUSY=[0.];_run=G.run_script
def slow_run(s,x):
    if BUSY[0] and x.endswith('M400'):
        log.append(x);t=RE.t+BUSY[0];return RE.run(BUSY[0])
    return _run(s,x)
ex.s.update(temperature=24.,target=0.);RE.run(1.2);home(2);go('change');RE.run(1);snap('Change: material');assert 'Nylon' in [x.text for x in ui.screen.rows];go('PETG');assert log[-1]=='M104 S230';RE.run(1);bars_=[bar()];S0=ui.screen
for t in(60.,120.,190.,226.):ex.s['temperature']=t;RE.run(1.);bars_.append(bar());t==120. and (snap('Change: heating'),same('heating'))
G.run_script=slow_run;BUSY[0]=0;ex.s['temperature']=229.
RE.run(1);bars_.append(bar());assert ui.screen is S0 and [x.label for x in ui.screen.rows]==['continue','cancel'],ui.screen.lines;assert log[-1].count('E-25.00')==2;same('swap');snap('Change: swap')
n1=len(log);ui._run=lambda script,done=None:(log.append(script),LATER.append(done));LATER=[]
go('continue');RE.run(1)
for k in range(12):
    RE.run(1);bars_.append(bar());assert not ui.screen.rows
    if k==5:snap('Change: loading');same('loading');key(CL);assert ui.screen is S0
del ui._run;LATER[0]();RE.run(1);bars_.append(bar());G.run_script=_run
assert bars_==sorted(bars_) and bars_[-1]==W-32 and len(set(bars_))>=10,bars_;snap('Change: check');same('check');go('done');RE.run(2);assert top()=='spool' and log[-1]=='M104 S0',(top(),log[-1]);go('back')
assert ui.screen.kind=='home'
# wrong filament before a print
assert U.same_material('PLA+','PLA-CF') and U.same_material('','PLA') and not U.same_material('PETG','PLA')
old=ui.spool;ui.spool=dict(ui.spool,material='PETG',name='Jet Black');ui.spool_due=1e9;ui._menu_start('thumb3.gcode');RE.run(8);snap('Start: other material');n1=len(log);key(CL);RE.run(.5);assert top()=='material' and len(log)==n1;snap('Wrong filament');same('wrong')
go('back');assert ui.screen.kind=='start';key(CL);go('swap');assert top()=='which';go('back');assert ui.screen.kind=='start',ui.screen.kind
key(CL);real_run=G.run_script;G.run_script=lambda s,x:log.append(x);go('print');G.run_script=real_run;assert log[-1].startswith('SDCARD_PRINT');ui.spool=old;ui.spool_due=0;ui.Goto_MainMenu();RE.run(1)
# calibration
G.ready_gcode_handlers.update(PROBE_CALIBRATE=1,PID_CALIBRATE=1);ob['configfile'].s['save_config_pending']=False
home(3);go('calib');RE.run(1);snap('Calibration');same()
go('fantest');assert log[-1]=='M106 S255';RE.run(2);snap('Fan test');same('fan');RE.run(3);snap('Fan test: question');same('fan?');go('Yes');assert log[-1]=='M106 S0' and top()=='calib'
go('fantest');RE.run(5);go('No');RE.run(.5);assert top()=='message';snap('Fan test: failed');key(CL);assert top()=='calib'
PEAKS=O(peaks=[]);ob['heaters']=O(lookup_heater=lambda n:O(control=PEAKS));go('Tune nozzle heater');snap('Heater tuning');same('pid?');ex.s['temperature']=25.;RE.run(1);LATER=[];ui._run=lambda script,done=None:(log.append(script),LATER.append(done));go('start');assert log[-1].startswith('PID_CALIBRATE HEATER=extruder TARGET=200');b_=[]
t0=RE.t;PEAKS.peaks.append((0.,0.))
for n in range(60):ex.s['temperature']=25.+n*2.95;RE.run(1)
b_.append(bar());snap('Heater tuning: heating');same('pid way up');assert 0<b_[0]<(W-32)*.3 and not ui.screen.swing.left
for n in range(140):
    ex.s['temperature']=200+(7 if n else 0)*math.sin(n/40*2*math.pi);RE.run(1)
    if n%20==10:PEAKS.peaks.append((ex.s['temperature'],RE.t-t0))
b_.append(bar());snap('Heater tuning: running');same('pid');sw=ui.screen.swing;assert sw.close and 'min' in sw.left and ui.screen.sub==U.tr('Nozzle')+', '+U.tr('round %d of %d')%(4,6),(sw.left,ui.screen.sub)
n=len(Br.calls) if hasattr(Br,'calls') else 0
RE.run(400);assert top()=='pid' and not ui.is_dimmed
ob['configfile'].s['save_config_pending']=True;PEAKS.peaks+=[(207.,RE.t-t0+k) for k in range(7)];RE.run(1);b_.append(bar());assert b_==sorted(set(b_)) and b_[-1]==W-32,b_;del ui._run;LATER[0]();RE.run(.5);assert top()=='save',(top(),ui.screen.lines);RE.run(400);assert ui.screen.kind=='saver';key(D);assert top()=='save','question lost';same();go('later');assert top()=='calib';ex.s.update(temperature=24.)
go('zoff');snap('Z offset: paper');go('start');assert log[-1]=='G28\nPROBE_CALIBRATE';mp.status={'is_active':True,'z_position':5.};RE.run(2);snap('Z offset: probe');key('long_click');mp.status={'is_active':False};RE.run(2);assert top()=='save',top();snap('Z offset: save');go('later');assert ui.screen.kind=='home';ob['configfile'].s['save_config_pending']=False
# settings of the screen are kept
home(4);go('screen');RE.run(1);snap('Screen settings');assert [x.text for x in ui.screen.rows][-1]==TR('Animations');go('Sort files');assert ui.settings['sort']=='name' and json.load(open(U.SETTINGS))=={'sort':'name'};RE.run(.5);snap('Screen: by name');same('settings')
key(D,CL);assert ui.settings['close']==30;RE.run(25);assert top()=='screen';RE.run(10);assert ui.screen.kind=='home'
ui._menu_files();names=[x.text for x in ui.screen.rows if not x.more][2:];assert names==sorted(names,key=str.lower),names
ui.changed={};ui.settings.update(sort='time',close=0);ui._read_settings();assert ui.settings['sort']=='name' and ui.settings['close']==30;ui.settings.update(sort='time',close=0);ui.Goto_MainMenu();RE.run(1)
ex.s.update(temperature=24.,target=0.);SID[0]=3;ui.spool_due=0;RE.run(3)
# blue spool, layers on the start screen
ui._menu_start('thumb3.gcode');RE.run(8);snap('Spool colour');key(D);snap('Layers selected');key(CL);key(*['up']*3);RE.run(5);snap('Scrolling layers');same();assert ui.screen.scrub==76//2-3
key(CL);snap('Layer menu');go(TR('Pause before layer %d')%36);RE.run(5);assert ui.screen.kind=='start' and ui.screen.scrub is None and list(ui._pauses('thumb3.gcode'))==[35];snap('Start with a pause')
assert ui.screen.sel==1;key(CL);key('up','up','up');key(CL);go('done');RE.run(3);ui._toggle_pause('thumb3.gcode',35);assert not ui._pauses('thumb3.gcode')
key(D,D,CL);assert top()=='files'
# skipping parts
shutil.copy('tests/data/parts.gcode','/tmp/e3v3se-ui-test/parts5.gcode')
EO.s['objects']=[{'name':f'PART_{k}.STL_ID_{k-1}_COPY_0'} for k in range(1,6)]
SID[0]=2;RE.run(35);ex.s.update(temperature=215.,target=215.);job('parts5',.5);assert ui.movie[1].names==[o['name'] for o in EO.s['objects']];RE.run(2);snap('Five parts')
key(CL);key('up');key(CL);assert top()=='tune';key(D);snap('Tune, more rows');go('skip');RE.run(3);assert ui.screen.kind=='skip';snap('Skip: part 1');key(D,D);RE.run(2);snap('Skip: part 3');same();key(CL);snap('Skip: confirm');go('gone');RE.run(1);assert EO.s['excluded_objects']==['PART_3.STL_ID_2_COPY_0'];assert ui.screen.kind=='print'
key('up',CL);go('skip');key(D,D);RE.run(3);snap('Skip: done');key(CL);assert ui.screen.kind=='skip';key(D,D,D);assert ui.screen.sel==5;key(CL);assert top()=='tune'
go('savez');assert top()=='message';key(CL)
go('back')
key(CL);RE.run(1.5);assert ps.s['state']=='paused';key('up',CL);assert 'filament' in [x.label for x in ui.screen.rows];snap('Tune when paused');go('filament');assert top()=='filament';go('back');assert top()=='tune';go('back')
assert ui.screen.kind=='print';RE.run(400);assert ui.is_dimmed and ui.screen.kind=='print';key(D);assert not ui.is_dimmed;key(CL) if ui.screen.sel==1 else key('up',CL)
RE.run(400);assert ps.s['state']=='printing' and not ui.is_dimmed,'must stay bright while printing'
ps.s['state']='complete';RE.run(3.5);assert ui.screen.kind=='done';key(CL);assert top()=='save',top();snap('Save Z after print');go('later');assert ui.screen.kind=='home'
ps.s['state']='standby';RE.run(2)
# slicer estimate at 0%
shutil.copy('/tmp/e3v3se-ui-test/thumb3.gcode','/tmp/e3v3se-ui-test/t0.gcode');ps.s.update(state='printing',filename='t0.gcode',print_duration=0.);sd.s.update(file_size=9,file_position=0,progress=0.);RE.run(3);assert U.long_time(ui._seconds_left(0.))=='47 min',ui._seconds_left(0.);ps.s['state']='cancelled';RE.run(2)
# the print screen is a grid: cards, tiles and buttons end on the same lines
def edges(line,horizontal):
    '''Where cards begin and end on one line of the screen.'''
    p=[P.i.getpixel((k,line) if horizontal else (line,k))!=(0,0,0) for k in range(W if horizontal else H)];return [k for k in range(1,len(p)) if p[k]!=p[k-1]]
job('thumb3',.6);RE.run(4);x,y,w,h=ui.INFO;rx,ry,rw,rh=ui.ROW;foot=ry+rh-3
if WIDE:
    assert edges(foot-6,True)==[6,80,84,158,162,236,240,314],edges(foot-6,True)
    assert edges(150,True)==[6,158] and edges(10,False)[:4]==[6+1,158-1,162+1,234-1] or edges(14,False)==[6,158,162,234],(edges(150,True),edges(14,False))
else:
    assert edges(foot-6,True)==[6,118,122,234] and edges(14,True)==[6,234] and edges(13,False)[:2]==[6,158] and edges(13,False)[-4:]==[238,274,278,314],(edges(foot-6,True),edges(13,False))
key(CL);RE.run(2);e=edges(foot-6,True);assert e[0]==6 and e[-1]==(314 if WIDE else 234) and [b-a for a,b in zip(e[1::2],e[2::2])]==[4,4],e
key(D,D);RE.run(16);ps.s['state']='cancelled';RE.run(2)
# pages of the print view
def frame():
    while ui.lcd.running:RE.run(.05)
    return P.i.copy()
import time as T;real=T.time;now=real();T.time=lambda:now  # 'Ends 14:25' must not change meanwhile
ps.s.update(filament_used=4210.);job('thumb3',.6);RE.run(6);m1=frame();key(D);assert ui.screen.page==1;RE.run(6);frame();snap('Temperatures while printing');same();key(D);assert ui.screen.page==2;RE.run(2);frame();snap('Numbers');same();key(D);assert ui.screen.page==2
key('up','up');assert ui.screen.page==0;RE.run(6);m2=frame();assert list(m1.getdata())==list(m2.getdata()),'model page must come back unchanged';T.time=real
key(D);key(CL);assert ui.screen.kind=='print' and ui.screen.page==0;RE.run(6);snap('Buttons from a page');same();RE.run(20);assert ui.screen.kind=='view'
ps.s['state']='cancelled';RE.run(2)
# getting ready, with a macro that heats to 150, homes, levels and heats to the end
U.LESSONS='/tmp/e3v3se-ui-test-lessons.json';shutil.rmtree(U.LESSONS,ignore_errors=True);os.path.exists(U.LESSONS) and os.unlink(U.LESSONS)
ob['configfile'].s['config']={'gcode_macro START_PRINT':{'gcode':'M140 S60\nM104 S150\nG28\nBED_MESH_CALIBRATE\nM109 S{E}'}}
open('/tmp/e3v3se-ui-test/begin.gcode','w').write(';TYPE:Custom\nSTART_PRINT BED_TEMP=60 EXTRUDER_TEMP=190\n'+open('tests/data/cube.gcode').read())
def goals():
    # only what Klipper heats to right now, never the end temperature from the file
    return tuple((ui.drawn.get(('row',n,'goal')) or [None])[0] and re.search(r'\d+.?$',ui.drawn['row',n,'goal'][0].replace('`','\u00b0'))[0] for n in('nozzle','bed'))
def start(name=''):
    MESH[0]='old';ex.s.update(temperature=30.,target=150.);bed.s.update(temperature=30.,target=60.);th.s['homed_axes']='xyz'
    ps.s.update(state='printing',filename='begin.gcode',print_duration=0.);sd.s.update(file_size=9,file_position=0,progress=0.);RE.run(3);seen=[];
    def step(n,w):
        for _ in range(n):RE.run(1);seen.append(ui.start.percent)
        frame();snap(w+name);same(w)
    ui._note_homing(False);ex.s['temperature']=150.;step(8,'Getting ready');assert goals()==(None,'60\u00b0') and ui._start_step()=='Homing',(goals(),ui._start_step());assert not ui.start.done,ui.start.done
    th.s['homed_axes']='xy';ui._note_homing(True);RE.run(1);assert not ui.start.done;th.s['homed_axes']='xyz';ui._note_homing(True);bed.s['temperature']=50.;step(10,'Homed');assert set(ui.start.done)=={'homing'}
    bed.s['temperature']=60.;RE.run(2);MESH[0]=None;RE.run(2)
    for _ in range(12):EV['homing:homing_move_end'](None);RE.run(3);seen.append(ui.start.percent)
    step(1,'Leveling');assert set(ui.start.done)=={'homing','bed'}
    MESH[0]='new';RE.run(2);assert goals()==(None,None) and ui._start_step()=='',(goals(),ui._start_step());ex.s['target']=190.;step(5,'Leveled');assert goals()==('190\u00b0',None) and ui._start_step()=='Heating',goals();assert 'nozzle' not in ui.start.done
    ex.s['temperature']=189.;step(4,'Ready');assert len(ui.start.done)==4 and seen==sorted(seen) and seen[-1]<=99,seen
    ps.s['print_duration']=2.;RE.run(3);frame();assert ui.start is None;same();ps.s['state']='cancelled';RE.run(2);return seen
# a long list turns the page at the edge, also with a knob that is faster than the display
ps.s['state']='standby';RE.run(2);ui._menu_files();RE.run(1);same('files');n=len(ui.screen.rows);FL,FY,v=ui.CARD_ROWS;assert n>v+2;key('up')
key(*[D]*(v-1));assert ui.screen.top==0;t0=RE.t;ui.key_event(D,RE.t);RE.run(.01)
while ui.lcd.running:RE.run(.005)
assert not errs,errs;print('next page after %.2fs'%(RE.t-t0));assert ui.screen.top==min(v-1,n-v);snap('Next page');same('page')
key(*[D]*n,w=.013);RE.run(1);assert ui.screen.sel==n-1 and ui.screen.top==n-v;same('end');key(*['up']*n,w=.013);RE.run(1);assert ui.screen.sel==ui.screen.top==0;same('start')
for k in range(150):ui.key_event([D,D,D,'up'][k%4] if k%60<40 else 'up',RE.t);RE.run(.007+.03*(k%3))
RE.run(1);same('fast')
ui._menu_control();RE.run(1);sent=[];_c=P.cmd;P.cmd=lambda f:(sent.append((RE.t,f[0])),_c(f));t0=RE.t;ui.key_event(D,RE.t);RE.run(.5);P.cmd=_c
print('selection moved after %.3fs with %d commands'%(sent[-1][0]-t0,len(sent)));assert 0x98 not in [c for _,c in sent],'no text for a click';same('frame');ui._menu_files();RE.run(1)
key(D);same();ui.key_event(D,RE.t);F=film('frame',.4);texts=lambda i:[sum(max(v)>200 and v[2]>150 for v in i.crop((FL+12,FY+U.ROW_H*k+5,W-18,FY+U.ROW_H*k+27)).getdata()) for k in range(v)]
assert len({tuple(texts(i)) for i in F})==1,'the frame touches a text';high=[sum(c==c565(U.ORANGE) for c in i.crop((FL+1,FY,FL+2,H)).getdata()) for i in F];assert max(high)>high[-1]+25 and high.index(max(high))<4,high;assert min(sum(c==c565(U.ORANGE) for c in i.crop((FL,FY,W-6,H)).getdata()) for i in F)>1200*(W-FL)//W,'the frame is gone for a moment';same('stretch')
for k in range(60):ui.key_event([D,D,'up',D,'up','up'][k%6],RE.t);RE.run(.004+.017*(k%5))
same('frame, fast')
def bars():return sum(P.i.getpixel((FL+1,FY+U.ROW_H*k+16))==c565(U.ORANGE) for k in range(v))
for how in(D,'up'):
    for k in range(v+2):
        ui.key_event(how,RE.t);t0=RE.t
        while RE.t<t0+.4:
            RE.run(.002);assert bars()<=2
            if RE.t>t0+.2:assert bars()==1
ui.Goto_MainMenu();RE.run(1)
# 100 and more need more room
sd.s['file_size']=0;job('thumb2',1.);RE.run(2);assert ui.drawn['info','number'][0]=='100' and ui.drawn['info','unit'][0]=='%',ui.drawn;snap('100%');same('100');ps.s['state']='cancelled';RE.run(2)
ui._menu_start('thumb2.gcode');RE.run(8);key(D,CL);ui.screen.scrub=97;ui.refresh();RE.run(1)
for k in range(4):key(D);assert ui.drawn['info','number'][0]==str(99+k),ui.drawn;same('layer %d'%(99+k));assert WIDE or ui.drawn['info','number'][4][1]<ui.drawn['info','title'][4][0]
snap('Layer above 100');key('up','up','up','up');same('back below 100');key(CL);go('back');ui.Goto_MainMenu();RE.run(1)
start();snap('First lines');assert set(json.load(open(U.LESSONS)))=={'homing','mesh','bed','nozzle','rest'};start(' again')
ex.s.update(target=0.);bed.s.update(target=0.)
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
# the display measures itself: the result is what the fake one needs
TICK[0]=.0513;said=[];gc=G();gc.respond_info=said.append;ui.cmd_TIMING(gc);print(said[0]);times={l.split(': ')[0]:float(l.split(': ')[1].split()[0]) for l in said[0].split('\n')[2:]}
want=1e3*(needs(b'\xaa\x98'+bytes(6)+b'\x03'+bytes(4)+b'Case_PLA_1h27m_butterfly')+.001);assert abs(times['text, menu']-want)<2 and abs(times['area 200 x 150']-10.2)<2 and len(times)==13 and ui.answer is None and ui.screen.kind=='home',(times,want)
# a grey picture from rectangles looks exactly as it should, however many are in a command
import random as RA;RA.seed(4);pic=Image.new('L',(160,120),90);pd_=ImageDraw.Draw(pic)
for _ in range(60):a_,b_=RA.randrange(150),RA.randrange(110);pd_.rectangle((a_,b_,a_+RA.randrange(1,30),b_+RA.randrange(1,30)),fill=RA.randrange(256))
pic.save('/tmp/e3v3se-ui-test.pgm')
TICK[0]=.0103 # as in our display file
for most in(11,16):
    FULL[0]=0;gp=G();gp.respond_info=said.append;gp.get=lambda k,d=None:'/tmp/e3v3se-ui-test.pgm';gp.get_int=lambda k,d=0,minval=0,maxval=0:{'GREYS':8,'RECTS':most}[k]
    ui.cmd_IMAGE_TEST(gp);print(said[-1],'memory',FULL[0]);assert said[-1].endswith(' s')
    got=P.i.crop((40,40,200,160));want=pic.point(lambda v:round(v/255*7)*255//7)
    assert all(p_==c565(U.rgb(q_,q_,q_)) for p_,q_ in zip(got.getdata(),want.getdata()))
    ui.Goto_MainMenu();RE.run(2)
TICK[0]=.0513
rep=Br.calls[:];Br.calls.clear();ui.cmd_TIMING(gc);assert 'no answer' in said[-1];Br.calls+=rep;RE.run(1);TICK[0]=0
ui.cmd_FONT_TEST(G());RE.run(2);snap('Font test');key(CL);assert ui.screen.kind=='home'
if not WIDE:
    pass
    ui.cmd_SPEED_TEST(G());RE.run(5);assert P.i.crop((0,48,240,248)).getcolors()!=[(48000,c565(U.ORANGE))];RE.run(40);snap('Speed test');assert P.i.crop((0,48,240,248)).getcolors()==[(48000,c565(U.ORANGE))]
    f=b'\xaa\x09'+struct.pack('>H',0x1234)+bytes((1,2,3,4,239,225,1,1))+b'\xcc\x33\xc3\x3c';assert SCRIPT.run(f)[0]==[(1,2,3,4,0x1234),(239,225,1,1,0x1234)]
    assert SCRIPT.run(b'\xaa\x09\x12\x34\xcc\x33\xc3\x3c')[0]==[];print('program lines per rectangle',(SCRIPT.run(f)[1]-SCRIPT.run(b'\xaa\x09\x12\x34\xcc\x33\xc3\x3c')[1])/2)
    key(CL);assert ui.screen.kind=='home'
# link test
n0=len(errs);ui.cmd_LINK_TEST(G());RE.run(6);RE.run(60);assert not ui.lcd.art;snap('Link test');i=P.i
h=H//2;assert i.crop((0,32,240,h)).getcolors()==[(240*(h-32),c565(U.ORANGE))] and i.crop((0,h,240,H-40)).getcolors()==[(240*(H-40-h),(0,0,0))],(i.save('/tmp/link.png'),i.crop((0,32,240,h)).getcolors(),i.crop((0,h,240,H-40)).getcolors(),errs[-1:],U.VERSION)
key(CL);assert ui.screen.kind=='link' and ui.lcd.pace==.009;RE.run(90);assert not ui.lcd.art;key(CL);assert ui.screen.kind=='home' and ui.lcd.pace==.003
# pause at a layer of the running print
job('thumb3',.3);RE.run(6);key(CL,'up',CL);go('Pause at a layer');RE.run(4);assert ui.screen.kind=='pick';snap('Pick a layer');now=ui.screen.first;key('up');assert ui.screen.scrub==now
key('fast_down','fast_down');RE.run(3);snap('Pause here');key(CL);assert list(ui._pauses('thumb3.gcode'))==[now+20] and ui.screen.kind=='print';snap('Pause marked');RE.run(25);assert ui.screen.kind=='view';frame();snap('Printing with a pause');assert TR('Pause at layer %d')%(now+21) in[v[0] for v in ui.drawn.values() if isinstance(v,tuple)],ui.drawn
sd.cmd_from_sd=True;sd.current_file=O(name='/tmp/e3v3se-ui-test/thumb3.gcode');n1=len(log)
sd.file_position=ui.movie[1].layers[now+20]-10;sd.gcode.run_script('G1 X1');assert log[n1:]==['G1 X1']
sd.file_position+=10;sd.gcode.run_script('G1 X2');assert log[n1:]==['G1 X1','PAUSE'] and sd.next_file_position==sd.file_position
RE.run(3);assert ps.s['state']=='paused' and ui.screen.kind=='print';snap('Paused at the layer');assert ui.drawn['info','word'][0]==TR('Paused') and ui.drawn['info',1][0]==TR('Before layer %d')%(ui.paused_at+1),ui.drawn;same();ps.s['state']='printing';sd.gcode.run_script('G1 X2');assert log[-1]=='G1 X2';RE.run(2);assert ui.paused_at is None
ps.s['state']='cancelled';RE.run(2)
# the finished screen waits a moment
ps.s['state']='cancelled';RE.run(2);job('thumb3',.9);RE.run(3);ps.s.update(state='complete');sd.s['file_size']=0;RE.run(1.4);assert ui.screen.kind=='view';RE.run(3);assert ui.screen.kind=='done';ps.s['state']='cancelled';RE.run(2)
assert U.without_time('Cube_PLA_12m3s')=='Cube_PLA' and U.without_time('a_4h51m')=='a' and U.without_time('part_v3')=='part_v3' and U.without_time('12m3s')=='12m3s'
# menu entries after the example of Prusa
ob['temperature_sensor raspberry_pi']=Stat(temperature=51.2);ob['system_stats']=Stat(sysload=.42);ex.s['power']=.31;ex.s['pressure_advance']=.04
ui._menu_info();RE.run(1);go('system');assert re.match(r'2\.0 [0-9a-f]{7}$',dict(ui.screen.facts)['Tile UI']),ui.screen.facts;key(CL);go('sensors');RE.run(1);snap('Sensors');assert ('Raspberry Pi','51\u00b0') in ui.screen.facts and '31%' in ui.screen.facts[0][1],ui.screen.facts;same()
key(CL);assert top()=='info';ui._menu_settings();go('restart');RE.run(1);snap('Restart');assert log[-1]!='FIRMWARE_RESTART';go('back');assert top()=='settings' and log[-1]!='FIRMWARE_RESTART'
go('restart','Restart');RE.run(1);assert log[-1]=='FIRMWARE_RESTART'
ps.s['state']='printing';RE.run(2);ui._ask_restart();RE.run(1);assert top()=='message';key(CL);ui._menu_tune();RE.run(1);go('Pressure adv.');key('up');key(CL);assert log[-1]=='SET_PRESSURE_ADVANCE ADVANCE=0.039',log[-1]
snap('Pressure advance');ps.s['state']='cancelled';RE.run(2);ui._menu_heat();RE.run(1);go('fan');key('fast_down');key(CL);assert log[-1].startswith('M106 S'),log[-1];snap('Fan');ui.Goto_MainMenu();RE.run(1)
# after the start the model stays in place and only changes its color
def begin():
    ps.s.update(state='printing',filename=NAME,print_duration=0.);sd.s.update(file_size=9,file_position=0,progress=0.,is_active=True)
shutil.copy('tests/data/cube.gcode','/tmp/e3v3se-ui-test/tiny.gcode')
for NAME in('thumb3.gcode','tiny.gcode'):
    ui.movie=(None,None);ui._menu_start(NAME);RE.run(8);assert ui.canvas[0][0] is ui.movie[1];box=(0,0,ui.STAGE_W,160);full=P.i.crop(box).copy()
    real_run=G.run_script;G.run_script=lambda s,x:(log.append(x),begin());ui.key_event(CL,RE.t);frames=[]
    for k in range(60):RE.run(.05);frames.append(P.i.crop(box).copy())
    G.run_script=real_run;assert ui.screen.kind=='view';snap('Started '+NAME);grey=frames[-1];a,b=full.load(),grey.load();assert full.getcolors()!=grey.getcolors()
    for k,f in enumerate(frames):
        c=f.load();bad=[(x,y) for x in range(ui.STAGE_W) for y in range(160) if c[x,y] not in(a[x,y],b[x,y])];assert not bad,(NAME,k,len(bad),min(bad),max(bad),f.save('/tmp/a.png'),grey.save('/tmp/b.png'),full.save('/tmp/c.png'))
    ps.s['state']='cancelled';sd.s['is_active']=False;RE.run(2)
# loading: the cube follows the number that the renderer leaves
real=U.make_movie;part='/tmp/e3v3se-ui-part';go_on=[0]
def slow(source,options,started):
    started(part);threading.current_thread().keep=1
    while not go_on[0]:threading.Event().wait(.002)
    return real(source,options)
shutil.copy('tests/data/cube.gcode','/tmp/e3v3se-ui-test/slow.gcode');U.make_movie=slow;ui.movie=(None,None);open(part,'w').write('0');ui._menu_start('slow.gcode');RE.run(.5);fills=[]
for v in(5,40,75):
    open(part,'w').write(str(v));RE.run(1.1);snap(f'Loading {v}%');assert ui.drawn.get('percent')==v,(v,ui.drawn);fills.append(ui.drawn['cube'])
assert fills==sorted(set(fills));go_on[0]=1
for _ in range(1500):
    RE.run(.05);threading.Event().wait(.02)
    if ui.movie[0]:break
RE.run(3);assert ui.movie[1],ui.movie
assert ui.canvas[0][0] is ui.movie[1];snap('Loaded');same();U.make_movie=real;ui.Goto_MainMenu();RE.run(1)
# a file uploaded again under the same name is read again
def model_of(name,old=None):
    for _ in range(1500):
        RE.run(.05);threading.Event().wait(.02)
        if ui.movie[0]==name and ui.movie[1] and ui.movie[1] is not old:return ui.movie[1]
    raise AssertionError(('no new model',name,ui.movie))
shutil.copy('tests/data/cube.gcode','/tmp/e3v3se-ui-test/again.gcode');ui._menu_start('again.gcode');first=model_of('again.gcode');RE.run(1)
ui._toggle_pause('again.gcode',1);assert ui._pauses('again.gcode');ui.estimates['again.gcode']=123;ui.Goto_MainMenu();RE.run(1)
shutil.copy('/tmp/e3v3se-ui-test/thumb3.gcode','/tmp/e3v3se-ui-test/again.gcode');ui._menu_start('again.gcode');second=model_of('again.gcode',first);RE.run(1)
assert len(second.layers)!=len(first.layers),(len(first.layers),len(second.layers));assert ui.canvas[0][0] is second
assert not ui._pauses('again.gcode'),ui._pauses('again.gcode');assert ui.estimates.get('again.gcode')!=123;snap('Uploaded again');ui.Goto_MainMenu();RE.run(1)
# close view of a small model
shutil.copy('tests/data/cube.gcode','/tmp/e3v3se-ui-test/cube.gcode')
ui._menu_start('cube.gcode');RE.run(8);frame();snap('Small model start');ui.Goto_MainMenu();RE.run(1)
for m in(8,50,80):
    job('cube',m/100);RE.run(5);frame();snap(f'Small model {m}%')
def drawing():
    """Seconds until the model is complete, seconds for its rectangles, messages."""
    t0=RE.t
    while not ui.lcd.art:RE.run(.002);assert RE.t<t0+5
    t1,n1=RE.t,P.n
    while ui.lcd.art:RE.run(.002)
    return RE.t-t0,RE.t-t1,P.n-n1
job('cube',.81);RE.run(3);n0=os.path.getsize('/tmp/e3v3se-ui-test/cube.gcode');sd.s.update(file_position=int(.83*n0),progress=.83);print('next layer: model drawn in %.2fs, %d messages'%drawing()[1:])
same('small model');ui.canvas=None;ui.drawn={};ui.lcd.redraw();print('whole model: done after %.2fs, model drawn in %.2fs, %d messages'%drawing())
ps.s['state']='cancelled';RE.run(2)
RE.run(400);assert ui.is_dimmed and ui.screen.kind=='saver';snap('Screensaver');key(D);assert ui.screen.kind=='home';RE.run(400);key(CL);assert ui.screen.kind=='home';RE.run(400);ps.s['state']='printing';RE.run(2);assert ui.screen.kind=='view' and not ui.is_dimmed;ps.s['state']='cancelled';RE.run(2);n=P.n
n=P.n;RE.run(20);print('idle frames in 20s',P.n-n,', most bytes waiting in the display',FULL[0])
q=RE.t;ui.Goto_MainMenu();
while ui.lcd.running:RE.run(.01)
print('full home redraw %.2fs'%(RE.t-q),'peak buffer',round(ui.lcd.serial.peak),'errors',len(errs),errs[:3])
assert not errs,errs
# the language changes at once, and stays after a restart
if LANG=='en':
    os.unlink(U.SETTINGS) if os.path.exists(U.SETTINGS) else None;ui._menu_screen();RE.run(1);seen=[]
    for k in range(len(U.LANGUAGES)):go('Language');rest();seen.append((ui.settings['language'],ui.screen.rows[1].text,ui.drawn['top','title'][0]));same('language');k==0 and snap('Language')
    assert seen==[('de','Sprache','Bildschirm'),('it','Lingua','Schermo'),('nl','Taal','Scherm'),('en','Language','Screen')],seen
    go('Language');assert json.load(open(U.SETTINGS))['language']=='de';ui.settings['language']='en';ui._read_settings();assert ui.settings['language']=='de'
    U.set_language('xx');assert U.tr('Back')=='Back';U.set_language('en');ui.settings['language']='en';ui.Goto_MainMenu();RE.run(1)
os.path.exists(U.SETTINGS) and os.unlink(U.SETTINGS);ps.s['state']='standby';ui.Goto_MainMenu();RE.run(2)
# messages of M117 and M118 for some seconds, also when many come
def say(text,c='M117'):
    ob['gcode'].ready_gcode_handlers[c](O(get_raw_command_parameters=lambda:text));RE.run(.6)
def popup():return ui.drawn.get(('row','popup')) or ui.drawn.get('popup')
base=rest();say('Filament is running low','M118');assert popup()=='Filament is running low';snap('Message on the main screen');RE.run(6);assert not popup() and list(rest().getdata())==list(base.getdata());same()
say('Door open');key(D);assert not popup() and ui.screen.sel==1;key('up');same()
ui._menu_control();RE.run(1);say('Wait for me','M118');RE.run(9);assert not popup();ui.Goto_MainMenu();RE.run(1);assert popup()=='Wait for me';RE.run(7)
say('// action:prompt_begin','M118');assert not popup()
job('thumb3',.5);RE.run(6);say('Please insert the blue filament now and press Resume when the nozzle is clean');snap('Message while printing');RE.run(6);assert not popup();frame();same()
key(D);RE.run(3);say('A long message '*12,'M118');assert popup();snap('Long message, temperatures');RE.run(6);assert not popup();frame();same();key('up');RE.run(1)
shown=set();most=P.n
for n in range(120):say('Layer %d of 120'%n);shown.add(popup())
assert shown=={None,'Layer 0 of 120'},shown
free=0
for n in range(200):say('Note '+'abcdefghij'[n//10%10]+'abcdefghij'[n%10]+'klmnopqrst'[n//100],'M118');free+=not popup()
assert free>60,('a flood must leave the tiles visible',free)
RE.run(30);key(CL);assert ui.screen.kind=='print';say('Not over the buttons','M118');assert not popup();RE.run(17);assert ui.screen.kind=='view' and popup()=='Not over the buttons';RE.run(7)
RE.run(ui.settings['dim']+5);assert ui.screen.kind=='timeleft';say('Still there?','M118');RE.run(1.5);assert ui.screen.kind=='view' and popup()=='Still there?';RE.run(8);assert ui.screen.kind=='timeleft';key(CL)
ui.settings['popups']=False;say('Silence','M118');RE.run(2);assert not popup();ui.settings['popups']=True
ps.s['state']='cancelled';RE.run(2);ps.s['state']='standby';RE.run(2);ui.Goto_MainMenu();RE.run(2)
# questions show what it is about
gm.s['homing_origin']=(0,0,-.045);ob['configfile'].s['settings']={'bltouch':{'z_offset':1.52}};ui._ask_restart();RE.run(1);snap('Restart, something is not saved');same();assert ui.drawn['fact',0,'value'][0]=='-0.045'
ui.Goto_MainMenu();ui._ask_save_z(-.045);RE.run(1);snap('Save Z offset, old and new');same();assert [ui.drawn['fact',k,'value'][0] for k in range(3)]==['1.520','-0.045','1.565']
ob['configfile'].s.pop('settings');gm.s['homing_origin']=(0,0,0);ui._ask_restart();RE.run(1);assert ('fact',0) not in ui.drawn;ui.Goto_MainMenu()
for badge in('error','warn','done','info'):ui.show_popup('Something happened while the printer was busy with something else',badge=badge);RE.run(1);snap('Message '+badge);same();ui.Goto_MainMenu()
job('thumb3',.42);RE.run(6);ui._menu_stop();RE.run(1);snap('Stop, what is lost');same();ui._run=lambda *a:None;go('stop');RE.run(1);snap('Stopping');same();assert ('fact',1,'value') in ui.drawn;del ui._run
ps.s['state']='cancelled';RE.run(2);ps.s['state']='standby';RE.run(2);ui.Goto_MainMenu();RE.run(2)
# QR codes: on the page for the phone and beside errors. A reader has to understand the picture
def reads(i):
    try:import cv2,numpy
    except ImportError:return None
    return cv2.QRCodeDetector().detectAndDecode(cv2.resize(numpy.array(i.convert('L')),None,fx=3,fy=3,interpolation=0))[0]
net=U.network_info;U.network_info=lambda:('192.168.178.50','good');ui._show_phone();RE.run(2);snap('QR code of the printer');same();assert reads(rest()) in(None,'http://192.168.178.50'),reads(rest())
key(D);RE.run(2);snap('QR code of the help');same();assert reads(rest()) in(None,U.HELP),reads(rest());key('up');RE.run(2);same();key(CL);assert top()=='info'
U.network_info=lambda:(U.tr('no connection'),'');ui._show_phone();RE.run(2);assert len(ui.screen.codes)==1;same();U.network_info=net
for text,code in(('Must home axis first: 120.000 90.000 5.000 [0.000]',True),('Heater extruder not heating at expected rate. '*5,False)):
    ui.Goto_MainMenu();ui.show_popup(text,badge='error');RE.run(2);snap('Error with code' if code else 'Long error');same()
    if code:assert ('qr' in ui.drawn) and reads(rest()) in(None,U.HELP)
    else:assert 'qr' not in ui.drawn
ui.Goto_MainMenu();RE.run(1)
# the emergency stop: at once with Stop or by holding the knob, only while getting ready
def emergency(how,name=None):
    global ui
    n=len(log);DOWN.clear();begin=RE.t
    if how=='hold':
        ui.key_event('press',RE.t);RE.run(.8);ui.key_event('long_click',RE.t);seen=[]
        for k in range(3):
            RE.run(.4);seen.append(ui.hold and ui.hold[0]);assert not DOWN
            if k==0 and name is None:snap('Hold for the emergency stop')
            if k<2:RE.run(.4)
        assert seen==[3,2,1],seen
        RE.run(.38);begin=RE.t;RE.run(.02)
    else:
        key(CL);assert ui.screen.kind=='print' and ui.screen.sel<2;key(*[D]*(2-ui.screen.sel));frame();begin=RE.t;ui.key_event(CL,RE.t)
    RE.run(.12);assert [d[0] for d in DOWN]==['shutdown'] and DOWN[0][1]-begin<=.13 and log[n:]==[],(DOWN,begin,log[n:])
    done=P.n;i=P.i.copy();ui.key_event(CL,RE.t);ui.key_event(D,RE.t);RE.run(5);assert P.n==done,'the mainboard takes nothing after a stop'
    if name:snap(name)
    assert [d[0] for d in DOWN]==['shutdown','firmware_restart'] and 1<=DOWN[1][1]-DOWN[0][1]<1.1 and U.STOPPED,DOWN
    # the same module after the restart
    RE.tm=[h for h in RE.tm if getattr(h[1],'__self__',None) not in(ui,ui.lcd)]
    ps.s.update(state='standby',filename='');Br.calls.clear();ui=MAKE();ui._update_interval=1.;ui.handle_ready();RE.run(5);frame()
    assert ui.screen.title=='halted' and not U.STOPPED;same()
    if name:snap(name+', after the restart')
    key(CL);assert ui.screen.kind=='home';RE.run(1);same()
def getting():
    MESH[0]=None;ex.s.update(temperature=30.,target=150.);ps.s.update(state='printing',filename='begin.gcode',print_duration=0.);sd.s.update(file_size=9,file_position=0,progress=0.);RE.run(4);assert ui.start is not None
getting();emergency('click','Emergency stop');getting();key(CL);emergency('hold');getting();emergency('hold')
# letting go cancels it and leaves nothing behind, on every kind of screen
def letgo(wait=1.5):
    DOWN.clear();ui.key_event('press',RE.t);RE.run(.8);ui.key_event('long_click',RE.t);RE.run(wait);assert ui.hold
    ui.key_event(D,RE.t);ui.key_event('release',RE.t);assert not ui.hold;RE.run(4);assert not DOWN;frame();same()
getting();letgo();ps.s['print_duration']=2.;RE.run(3);assert ui.start is None
k=ui.screen;letgo();letgo(.2);letgo(2.2);assert ui.screen is k
for page in range(1,U.PAGES):key(D);RE.run(2);letgo();assert ui.screen.page==page
key(*['up']*(U.PAGES-1));key(CL);assert ui.screen.kind=='print';letgo();key(CL) if 0 else None
RE.run(20);n=len(log);ui.key_event('press',RE.t);RE.run(.2);ui.key_event('release',RE.t);ui.key_event(CL,RE.t);RE.run(1);assert ui.screen.kind=='print' and not ui.hold
RE.run(20);emergency('hold','Emergency stop while printing')
# on the main screen, in menus and when it is dark, too, but not while the Z offset is measured
RE.run(3);letgo();snap('After letting go');assert ui.screen.kind=='home'
for menu in(ui._menu_control,ui._menu_settings):menu();RE.run(1);letgo();letgo(.2)
ui.Goto_MainMenu();RE.run(ui.settings['dim']+5);letgo();emergency('hold')
ui.checkkey=ui.ManualProbeProcess;ui._begin_hold=lambda:1/0;assert not ui._can_stop();ui.checkkey=None;del ui._begin_hold
ui.show(U.Screen('menu','wait','home',lines=[U.tr('Homing'),U.tr('All axes move to their end.')]));RE.run(1);letgo();emergency('hold')
ps.s['state']='cancelled';RE.run(2)
assert not errs,errs
OUT=f'build/screens-{ACC}'+'-sideways'*WIDE+(LANG!='en')*('-'+LANG);shutil.rmtree(OUT,ignore_errors=True);os.makedirs(OUT)
for n,(name,i) in enumerate(shots):i.save('%s/%02d %s.png'%(OUT,n,re.sub(r'[^A-Za-z0-9 %-]','',name)))
if LANG!='en':
    # Names of files, spools and messages may be cut, our own texts never
    own=set(U.LANGUAGES[LANG]['texts'].values());words=[re.split(r'%[+\d.]*\w',t) for t in own]
    bad={k:v for k,v in CUTS.items() if any(''.join(w).strip() and len(''.join(w))>2 and all(U.ui_text(q) in k for q in w) and len(k)<len(''.join(w))+22 for w in words)}
    print(LANG,'cut off:');[print('  %r -> %r'%i) for i in sorted(bad.items())]
    assert not bad or os.environ.get('CUT_OK')
print(len(shots),'screens OK')
