"""Draw every image and assign it to a slot of the stock firmware.

Images already listed in src/image_map.json keep their slot. With MOVE=1, those
that no longer fit get a new one: then flash the display and update the module
together, and build the other color afterwards without MOVE.
Usage: make_images.py OUTPUT_DIR (called by build.py)
"""
import sys,os,json,math,shutil
HERE=os.path.dirname(os.path.abspath(__file__))
R=os.environ['TJC_TOOLS'];sys.path[:0]=[HERE,R]
import drawing as sim
from drawing import *
from PIL import ImageChops
THEME=os.environ.get('THEME','orange')
SIDEWAYS=os.environ.get('LAYOUT')=='sideways'
OR=sim.OR={'orange':(255,110,16),'green':(112,196,48)}[THEME]
_i0=sim.icon
sim.icon=lambda n,w,h,fg=WH,bg=PN,ac=None,pad=.18:_i0(n,w,h,fg,bg,ac or OR,pad)
from build_firmware import resource_index,encode_for_slot
from tjc_compress import image_to_rgb565
import cairocffi as C
MAP=os.path.join(HERE,'../src/image_map.json');OUT=sys.argv[1]
OI=sim.icon
NEW={'spool','skip','graph','mesh','stats','save','load','unload','layers'}
def newicon(n,sz,fg,bg,ac):
    q=4;i=Image.new('RGB',(sz*q,sz*q),bg);d=ImageDraw.Draw(i);u=sz*q/24;P=lambda *a:[v*u for v in a];w=int(2.6*u)
    L=lambda p,c:d.line(P(*p),fill=c,width=w,joint='curve')
    if n=='spool': d.ellipse(P(2,2,22,22),outline=fg,width=w);d.ellipse(P(8,8,16,16),outline=ac,width=w)
    elif n=='skip': d.rectangle(P(3,3,21,21),outline=fg,width=w);L((8,8,16,16),ac);L((16,8,8,16),ac)
    elif n=='graph': L((3,2,3,21,22,21),fg);L((6,17,11,9,15,13,21,4),ac)
    elif n=='mesh':
        d.polygon(P(12,3,23,11,12,19,1,11),outline=fg,width=w);L((6.5,7,17.5,15),ac);L((17.5,7,6.5,15),ac)
    elif n=='stats': d.rectangle(P(3,12,7,21),fill=fg);d.rectangle(P(10,3,14,21),fill=ac);d.rectangle(P(17,8,21,21),fill=fg)
    elif n=='save': L((12,2,12,13),ac);L((7,9,12,14,17,9),ac);L((3,15,3,21,21,21,21,15),fg)
    elif n=='load': L((12,2,12,14),ac);L((7,9,12,14,17,9),ac);L((4,20,20,20),fg)
    elif n=='unload': L((12,15,12,3),ac);L((7,8,12,3,17,8),ac);L((4,20,20,20),fg)
    elif n=='layers':
        for y,c in((15,fg),(11,fg),(7,ac)): d.polygon(P(12,y-5,22,y,12,y+5,2,y),fill=bg,outline=c,width=int(2*u))
    return i.resize((sz,sz),Image.LANCZOS)
def strip(names):
    i=Image.new('RGB',(208,64),BG)
    for k,n in enumerate(names): i.paste(OI(n,64,64,WH,PN,OR,.2),(72*k,0))
    return i
def stat(name,s=20):
    """Small icons of the print screen, on the color of a tile."""
    k=8;i=Image.new('RGB',(s*k,s*k),PANEL);d=ImageDraw.Draw(i);u=s*k/20.;w=int(1.9*u);fg=(150,150,150)
    P=lambda *p:[(x*u,y*u) for x,y in p]
    if name=='nozzle':
        d.line(P((4,2.5),(16,2.5),(16,9),(12.3,13.5),(7.7,13.5),(4,9),(4,2.5),(8,2.5)),fill=fg,width=w,joint='curve')
        d.rounded_rectangle((9*u,15.8*u,11*u,19*u),u,fill=OR)
    elif name=='bed':
        d.rounded_rectangle((2*u,15.6*u,18*u,17.6*u),u,fill=fg)
        for x in (5.5,10,14.5): d.line(P(*[(x+1.3*math.sin(t/20.*2*math.pi),2.5+t*.5) for t in range(21)]),fill=OR,width=w,joint='curve')
    elif name=='speed':
        d.arc((2*u,3.5*u,18*u,19.5*u),180,360,fill=fg,width=w);d.line(P((10,11.8),(14,7)),fill=OR,width=w);d.ellipse((8.4*u,10.2*u,11.6*u,13.4*u),fill=OR)
    elif name=='fan':
        m=Image.new('L',i.size)
        for q in range(4):
            b=Image.new('L',i.size);ImageDraw.Draw(b).ellipse((9.2*u,1.4*u,15.6*u,9.6*u),fill=255);m=ImageChops.lighter(m,b.rotate(90*q,center=(10*u,10*u)))
        i.paste(fg,(0,0),m);d.ellipse((7.4*u,7.4*u,12.6*u,12.6*u),fill=PANEL);d.ellipse((8.5*u,8.5*u,11.5*u,11.5*u),fill=OR)
    return i.resize((s,s),Image.LANCZOS)
PANEL=(40,40,40)
im={'stat_'+n:stat(n) for n in('nozzle','bed','speed','fan')}
# For the test pages
im['i_home']=OI('home',20,20,WH,BG,OR,.06);im['t_main']=label('Ender-3 V3 SE',183,22,WH,BG,15,wg=700);im['r_print']=strip(['tune','pause','stop'])
import shape_slots
SHAPES=shape_slots.sizes('sideways' if SIDEWAYS else 'upright')
def tile(name,w,h,on):
    """One tile of the main screen: smooth corners, the icon in the middle."""
    q=4;bg=OR if on else (40,40,40);fg=ac=BG if on else WH
    m=Image.new('L',(w*q,h*q));ImageDraw.Draw(m).rounded_rectangle((0,0,w*q-1,h*q-1),7*q,fill=255)
    i=Image.new('RGB',(w,h),BG);i.paste(bg,(0,0),m.resize((w,h),Image.LANCZOS))
    z=70 if name=='print' else 34;n={'filament':'spool','control':'move','macros':'macro'}.get(name,name)
    i.paste(newicon(n,z,fg,bg,ac) if n in NEW else OI(n,z,z,fg,bg,ac,.04),((w-z)//2,(h-z)//2));return i
for k,(w,h) in SHAPES.items():
    kind,n=k.split('_');im[k]=tile(n,w,h,kind=='pick')
# The display shows these itself while it is flashed
ring={}
for p in range(101):
    i=Image.new('RGB',(92,40 if SIDEWAYS else 92),BG);ImageDraw.Draw(i).text((46,34 if SIDEWAYS else 56),f'{p}%',WH,sans(34 if p<100 else 32,700),anchor='ms');ring[p]=i
fw=open(os.environ['STOCK_TFT'],'rb').read();idx=resource_index(fw)
libs=[(0,1,range(9,110)),(6,582,range(1,177)),(9,782,range(1,177)),(12,982,range(1,177)),(15,1182,range(1,177)),(17,1382,range(1,177))]
pool={}
for lib,base,rg in libs:
    for p in rg:
        if base+p in idx:
            _,w,h,a=idx[base+p];pool.setdefault((w,h),[]).append((a,lib,p,base+p))
for p in list(range(105,140)):
    r=2382+p
    if r in idx and idx[r][1:3]==(20,20): pool[(20,20)].append((idx[r][3],27,p,r))
shutil.rmtree(OUT,ignore_errors=True);os.makedirs(OUT);M={}
def need(i): 
    px=image_to_rgb565(i,*i.size);return len(encode_for_slot(px,*i.size,10**9)[0]),px
old={k:v for k,v in json.load(open(MAP)).items() if k in im};old.update({k:v[:2] for k,v in shape_slots.slots(open(os.environ['PLAIN_TFT'],'rb').read()).items()});B={0:1,6:582,9:782,12:982,15:1182,17:1382,27:2382}
MOVE=os.environ.get('MOVE');moved=[]
for k,(l,p) in old.items():
    rid=B[l]+p;s=next(x for x in pool[im[k].size] if x[3]==rid)
    if MOVE and encode_for_slot(need(im[k])[1],*im[k].size,s[0])[0] is None: moved.append(k);continue
    for colors in (0,12,8,6,5,4):
        if colors: im[k]=im[k].quantize(colors,dither=0).convert('RGB');print('simplified',k,colors)
        n,px=need(im[k])
        if encode_for_slot(px,*im[k].size,s[0])[0] is not None: break
    if encode_for_slot(px,*im[k].size,s[0])[0] is None: sys.exit(f'{k} no longer fits: {n}>{s[0]}')
    pool[im[k].size].remove(s);M[k]=(l,p);im[k].save(f'{OUT}/id{rid:04d}_{im[k].width}x{im[k].height}.png')
todo=sorted(((need(i)[0],k) for k,i in im.items() if k not in M),reverse=True)
for n,k in todo:
    c=sorted(x for x in pool.get(im[k].size,[]) if x[0]>=n*(1.05 if MOVE else 1) or not MOVE and encode_for_slot(need(im[k])[1],*im[k].size,x[0])[0] is not None)
    if not c: print(sorted(x[0] for x in pool.get(im[k].size,[]))[-6:]);sys.exit(f'no slot for {k} {im[k].size} needs {n}; left {len(pool.get(im[k].size,[]))}')
    s=c[0];pool[im[k].size].remove(s);M[k]=(s[1],s[2]);im[k].save(f'{OUT}/id{s[3]:04d}_{im[k].width}x{im[k].height}.png')
print('moved',moved)
for p,i in ring.items():
    if encode_for_slot(need(i)[1],*i.size,idx[2527+p][3])[0] is None: sys.exit(f'{p}% no longer fits')
    i.save(f'{OUT}/id{2527+p:04d}_{i.width}x{i.height}.png')
i=splash(THEME,'sideways' if SIDEWAYS else 'upright');n,px=need(i);a=idx[0][3];assert idx[0][1:3]==i.size
if encode_for_slot(px,*i.size,a)[0] is None: sys.exit(f'start picture too big: {n}>{a}')
i.save(f'{OUT}/id0000_{i.width}x{i.height}.png');print('start picture',n,'of',a,'bytes')
print('images',len(M))
json.dump(M,open(MAP,'w'),indent=0,sort_keys=True)
