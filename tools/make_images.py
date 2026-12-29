"""Draw every image and assign it to a slot of the stock firmware.

Images already listed in src/image_map.json keep their slot. With MOVE=1, those
that no longer fit get a new one: then flash the display and update the module
together, and build the other color afterwards without MOVE.
Usage: make_images.py OUTPUT_DIR (called by build.py)
"""
import sys,os,json,shutil,glob
HERE=os.path.dirname(os.path.abspath(__file__))
R=os.environ['TJC_TOOLS'];sys.path[:0]=[HERE,R]
import drawing as sim
from drawing import *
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
def glyph(name,fg,bg,ac):
    if name in NEW: return newicon(name,20,fg,bg,ac)
    if name in('x','y','zaxis','e','fan','flow','ok','pla','petg','tpu'):
        i=Image.new('RGB',(20,20),bg);d=ImageDraw.Draw(i)
        if name=='fan':
            s=OI('cool',20,20,fg,bg,ac,.06);d=ImageDraw.Draw(s);d.ellipse((7,7,12,12),fill=ac);return s
        if name=='flow':
            s=OI('nozzle',20,20,fg,bg,ac,.06);return s
        if name=='ok':
            d.line((3,10,8,15,17,5),fill=ac,width=3);return i
        if name in('pla','petg','tpu'): return OI('preheat',20,20,fg,bg,ac,.06)
        t={'x':'X','y':'Y','zaxis':'Z','e':'E'}[name];d.text((10,10),t,fg,sans(18,700),anchor='mm');return i
    return OI(name,20,20,fg,bg,ac,.12 if name=='more' else .06)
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
ICONS='back print folder nozzle bed speed preheat z home motor cool info move fan flow x y zaxis e macro tune settings ok stop spool skip graph mesh stats save load unload'.split()
LABELS={'back':'Back','nozzle':'Nozzle','bed':'Bed','fan':'Fan','speed':'Speed','flow':'Flow','zoff':'Z offset','home':'Auto home','motor':'Disable motors','cool':'Cooldown','info':'Info','pla':'Preheat PLA','petg':'Preheat PETG','tpu':'Preheat TPU','mx':'Move X','my':'Move Y','mz':'Move Z','me':'Extruder','ok':'OK','start':'Start print','stop':'Stop print','keep':'Keep printing','savez':'Save Z offset','filament':'Filament','skip':'Skip a part','graph':'Temperatures','mesh':'Bed mesh','stats':'Statistics','system':'System','spool':'Spool','load':'Load filament','unload':'Unload filament','more':'Load more','continue':'Continue','done':'Done','later':'Not now','savenow':'Save and restart','cancel':'Cancel','macros':'Macros','axis':'Move axis','heat':'Temperature','level':'Level the bed','sensors':'Sensors','restart':'Restart Klipper','purge':'Purge'}
TITLES={'main':'Ender-3 V3 SE','printing':'Printing','paused':'Paused','preheat':'Preheat','move':'Move','macros':'Macros','settings':'Settings','info':'Info','files':'Select file','tune':'Tune','start':'Start print?','stop':'Stop print?','message':'Message','done':'Print done','probe':'Z calibration','wait':'Please wait','filament':'Filament','skip':'Skip a part','graph':'Temperatures','mesh':'Bed mesh','stats':'Statistics','system':'System','spool':'Choose spool','save':'Save?','control':'Control','heat':'Temperature','sensors':'Sensors','restart':'Restart'}
TL={'print':'Print','preheat':'Preheat','move':'Move','macros':'Macros','settings':'Settings','info':'Info','tune':'Tune','pause':'Pause','resume':'Resume','stop':'Stop'}
def strip(names):
    i=Image.new('RGB',(208,64),BG)
    for k,n in enumerate(names): i.paste(OI(n,64,64,WH,PN,OR,.2),(72*k,0))
    return i
def resume_icon(n,w,h,fg=WH,bg=PN,ac=OR,pad=.18):
    if n!='resume': return _o(n,w,h,fg,bg,ac,pad)
    i=Image.new('RGB',(w*4,h*4),bg);ImageDraw.Draw(i).polygon([(w*1.4,h),(w*1.4,h*3),(w*3,h*2)],fill=ac);return i.resize((w,h),Image.LANCZOS)
_o=OI;OI=resume_icon
im={}
for n in ICONS:
    im['i_'+n]=glyph(n,WH,BG,OR);im['s_'+n]=glyph(n,BG,OR,BG)
im['i_more']=glyph('more',GR,BG,OR);im['s_more']=glyph('more',BG,OR,BG)
for k,t in LABELS.items(): im['l_'+k]=label(t,143,30,WH,BG,14);im['m_'+k]=label(t,143,30,BG,OR,14)
for k,t in TITLES.items(): im['t_'+k]=label(t,183,22,WH,BG,15,wg=700)
for k,t in TL.items(): im['b_'+k]=label(t,68,22,WH,BG,13,'c');im['c_'+k]=label(t,68,22,OR,BG,13,'c')
for k in('Remaining','Elapsed','Ends at'): im['g_'+k.split()[0].lower()]=label(k,68,22,GR,BG,12.5)
im['r_home1']=strip(['print','preheat','move']);im['r_home2']=strip(['macro','settings','info'])
im['r_print']=strip(['tune','pause','stop']);im['r_paused']=strip(['tune','resume','stop'])
def big(n):
    i=Image.new('RGB',(64,64),PN);z=newicon(n,40,WH,PN,OR);i.paste(z,(12,12));return i
def arrow():
    i=Image.new('RGB',(64,64),PN);d=ImageDraw.Draw(i);d.rectangle((28,29,49,34),fill=WH);d.polygon([(15,32),(29,18),(29,46)],fill=WH);return i
def tiles(*t):
    i=Image.new('RGB',(208,64),BG)
    for k,x in enumerate(t):
        if x: i.paste(x,(72*k,0))
    return i
im['r_again']=tiles(OI('print',64,64,WH,PN,OR,.2),arrow())
im['r_mesh']=tiles(big('mesh'),arrow())
for n,c in enumerate('0123456789:-'):
    i=Image.new('RGB',(20,20),BG);ImageDraw.Draw(i).text((6.5,18),c,WH,sans(22),anchor='ms');im['d_%d'%n]=i
for n,c in((12,'h'),(13,'m')):
    i=Image.new('RGB',(20,20),BG);ImageDraw.Draw(i).text((1,18),c,WH,sans(14),anchor='ls');im['d_%d'%n]=i
GN=int(os.environ.get('GN','8'))
def bed():
    W2,H2=208,120;f=C.ImageSurface(C.FORMAT_RGB24,W2,H2);c=C.Context(f);c.set_antialias(C.ANTIALIAS_NONE);k=lambda x:c.set_source_rgb(*[v/255 for v in x])
    k(BG);c.paint();T=lambda u,v:(W2/2+(u-v)*(W2/2-3),4+(u+v)*(H2/2-8))
    def poly(p,col):
        c.move_to(*p[0]);[c.line_to(*q) for q in p[1:]];c.close_path();k(col);c.fill()
    l,b,r=T(0,1),T(1,1),T(1,0)
    poly([l,b,r,(r[0],r[1]+6),(b[0],b[1]+6),(l[0],l[1]+6)],(28,30,34))
    poly([T(0,0),r,b,l],(44,48,54))
    c.set_line_width(1);k((92,98,106))
    for n in range(1,GN):
        for p,q in((T(n/GN,0),T(n/GN,1)),(T(0,n/GN),T(1,n/GN))): c.move_to(*p);c.line_to(*q);c.stroke()
    c.set_line_width(1.6);k((150,156,164));c.move_to(*T(0,0))
    for q in(r,b,l): c.line_to(*q)
    c.close_path();c.stroke();f.flush()
    return Image.frombuffer('RGB',(W2,H2),bytes(f.get_data()),'raw','BGRX',f.get_stride(),1).copy()
im['r_bed']=bed()
def grid(cell,shift,low):
    """Grid of the close view; it repeats, so four copies fill any screen."""
    i=Image.new('RGB',(208,120),(44,48,54));p=i.load()
    for y in range(120):
        for x in range(208):
            if (x-shift-2*(y-low))%cell<2 or (x-shift+2*(y-low)+1)%cell<2: p[x,y]=(92,98,106)
    return i
for cell in(32,64):
    for low in range(0,cell//4,8):
        for shift in range(0,cell,8): im['q_%d_%d'%(cell,shift)+('_%d'%low if low else '')]=grid(cell,shift,low)
import shape_slots
SHAPES=shape_slots.sizes('sideways' if SIDEWAYS else 'upright')
def tile(name,w,h,on):
    """One tile of the main screen: smooth corners, the icon in the middle."""
    q=4;bg=OR if on else (40,40,40);fg=BG if on else WH;ac=BG if on else OR
    m=Image.new('L',(w*q,h*q));ImageDraw.Draw(m).rounded_rectangle((0,0,w*q-1,h*q-1),7*q,fill=255)
    i=Image.new('RGB',(w,h),BG);i.paste(bg,(0,0),m.resize((w,h),Image.LANCZOS))
    z=70 if name=='print' else 34;n={'filament':'load','control':'move'}.get(name,name)
    i.paste(newicon(n,z,fg,bg,ac) if n in NEW else OI(n,z,z,fg,bg,ac,.04),((w-z)//2,(h-z)//2));return i
for k,(w,h) in SHAPES.items():
    kind,n=k.split('_');im[k]=label(n.capitalize(),w,h,WH,BG,28,wg=700) if kind=='name' else tile(n,w,h,kind=='pick')
ring={}
for p in range(101):
    i=Image.new('RGB',(92,40 if SIDEWAYS else 92),BG);ImageDraw.Draw(i).text((46,36 if SIDEWAYS else 56),f'{p}%',WH,sans(36 if p<100 else 32,600),anchor='ms');ring[p]=i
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
old=json.load(open(MAP));old.update({k:v[:2] for k,v in shape_slots.slots(open(os.environ['PLAIN_TFT'],'rb').read()).items()});B={0:1,6:582,9:782,12:982,15:1182,17:1382,27:2382}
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
bad=0
for p,i in ring.items():
    n,px=need(i);a=idx[2527+p][3]
    if encode_for_slot(px,*i.size,a)[0] is None: bad+=1
    i.save(f'{OUT}/id{2527+p:04d}_{i.width}x{i.height}.png')
i=(splash_sideways if SIDEWAYS else splash)(THEME);n,px=need(i);a=idx[0][3];assert idx[0][1:3]==i.size
if encode_for_slot(px,*i.size,a)[0] is None: sys.exit(f'start picture too big: {n}>{a}')
i.save(f'{OUT}/id0000_{i.width}x{i.height}.png');print('start picture',n,'of',a,'bytes')
print('images',len(M),'+101 percent; percent too big:',bad,'left',{k:len(v) for k,v in pool.items() if k in{x.size for x in im.values()}})
json.dump(M,open(MAP,'w'),indent=0,sort_keys=True)
