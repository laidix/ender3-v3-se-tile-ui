"""Icons and labels in the style of the UI."""
import cairocffi as C, math, os
from PIL import Image, ImageDraw, ImageFont
W,H=240,320
BG=(0,0,0);OR=(255,110,16);WH=(255,255,255);GR=(150,150,150);PN=(34,34,34);LN=(60,60,60)
MONO='/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf'
INTER=os.environ.get('INTER','/usr/share/fonts/opentype/inter')
CELL={'6x12':(6,12,10),'8x16':(8,16,13.33),'12x24':(12,24,20),'16x32':(16,32,26.67),'24x48':(24,48,40)}
def sans(sz,wg=600):
    return ImageFont.truetype(f"{INTER}/Inter-{'Bold' if wg>=700 else 'SemiBold'}.otf",sz)
def label(t,w,h,fg=WH,bg=BG,sz=14,al='l',wg=600):
    i=Image.new('RGB',(w,h),bg);d=ImageDraw.Draw(i);f=sans(sz,wg)
    assert d.textlength(t,f)<=w,(t,w)
    d.text((0 if al=='l' else w/2,h/2),t,fg,f,anchor='lm' if al=='l' else 'mm');return i
def icon(name,w,h,fg=WH,bg=PN,ac=OR,pad=.18):
    s=C.ImageSurface(C.FORMAT_RGB24,w,h);c=C.Context(s);k=lambda x:[v/255 for v in x]
    c.set_source_rgb(*k(bg));c.paint()
    z=min(w,h)*(1-2*pad);c.translate((w-z)/2,(h-z)/2);c.scale(z/24,z/24)
    c.set_line_width(2.4 if z>25 else 2.8);c.set_line_cap(C.LINE_CAP_ROUND);c.set_line_join(C.LINE_JOIN_ROUND)
    F=lambda x:c.set_source_rgb(*k(x))
    def L(*p,close=False):
        c.move_to(*p[0]);[c.line_to(*q) for q in p[1:]]
        if close:c.close_path()
    F(fg)
    def heat(xs,y0,y1):
        m=(y1-y0)/2
        for x in xs:
            c.move_to(x,y1);c.curve_to(x-3,y1-m*.7,x+3,y0+m*.7,x,y0);c.stroke()
    if name=='print': L((5,2),(14,2),(19,7),(19,22),(5,22),close=True);c.stroke();F(ac);L((10,10),(16,14),(10,18),close=True);c.fill()
    elif name=='preheat': L((2,21),(22,21));c.stroke();F(ac);heat((6,12,18),3,16)
    elif name=='bed': L((2,20),(22,20));c.stroke();F(ac);heat((7,12,17),4,15)
    elif name=='nozzle': L((5,3),(19,3),(19,11),(14,16),(14,18),(10,18),(10,16),(5,11),close=True);c.stroke();F(ac);L((12,22),(12,22.2));c.stroke()
    elif name=='move':
        for a in range(4):
            c.save();c.translate(12,12);c.rotate(a*math.pi/2);L((0,-4),(0,-10.5));L((-3.2,-7.6),(0,-10.8),(3.2,-7.6));c.stroke();c.restore()
        F(ac);c.arc(12,12,2.2,0,7);c.fill()
    elif name=='macro': L((2,4),(22,4),(22,20),(2,20),close=True);c.stroke();F(ac);L((6,9),(10,12),(6,15));L((13,15.5),(18,15.5));c.stroke()
    elif name in('settings','tune'):
        for y,x in((5,16),(12,7),(19,14)):
            F(fg);L((2,y),(22,y));c.stroke();F(bg);c.arc(x,y,4,0,7);c.fill();F(ac);c.arc(x,y,2.7,0,7);c.fill()
    elif name=='info': c.arc(12,12,10,0,7);c.stroke();F(ac);L((12,11),(12,17));c.stroke();c.arc(12,7,1.6,0,7);c.fill()
    elif name=='pause': c.rectangle(5,3,5,18);c.rectangle(14,3,5,18);c.fill()
    elif name=='stop': F(ac);c.rectangle(4,4,16,16);c.fill()
    elif name=='home': L((2,12),(12,3),(22,12));L((5,11),(5,21),(19,21),(19,11));c.stroke()
    elif name=='motor': c.arc(12,12,9,-1,4.14);c.stroke();L((12,2),(12,11));c.stroke()
    elif name=='z': L((2,21),(22,21));c.stroke();F(ac);L((12,3),(12,16));L((8,7),(12,3),(16,7));L((8,12),(12,16),(16,12));c.stroke()
    elif name=='cool':
        for a in range(3):
            c.save();c.translate(12,12);c.rotate(a*math.pi/3);L((0,-10),(0,10));c.stroke();c.restore()
    elif name=='speed': c.arc(12,14,10,math.pi,0);c.stroke();F(ac);L((12,14),(17,8));c.stroke()
    elif name=='back': L((13,5),(6,12),(13,19));L((6,12),(20,12));c.stroke()
    elif name=='folder': L((2,5),(9,5),(12,8),(22,8),(22,20),(2,20),close=True);c.stroke()
    elif name=='more': L((9,5),(16,12),(9,19));c.stroke()
    s.flush();return Image.frombuffer('RGB',(w,h),bytes(s.get_data()),'raw','BGRX',s.get_stride(),1).copy()

def splash(theme):
    """Start-up picture: a cube of tiles on the grid, like the print screen."""
    S=3;top,left,right={'orange':((255,106,16),(196,84,12),(143,60,8)),
                        'green':((120,200,40),(88,150,28),(60,106,18))}[theme]
    f=C.ImageSurface(C.FORMAT_RGB24,W*S,H*S);c=C.Context(f);c.scale(S,S)
    color=lambda t:c.set_source_rgb(*[v/255 for v in t])
    P=lambda x,y,z,k=50:(120+(x-y)*k,122+(x+y)*k/2-z*k*1.2)
    def poly(p,t):
        color(t);c.move_to(*p[0]);[c.line_to(*q) for q in p[1:]];c.close_path();c.fill()
    def box(x,y,w,h,t): color(t);c.rectangle(x,y,w,h);c.fill()
    box(0,0,W,H,BG);color((46,50,56));c.set_line_width(1)
    for k in range(-12,13):
        for a,b in(((k,-12),(k,12)),((-12,k),(12,k))):
            c.move_to(*P(*a,0,25));c.line_to(*P(*b,0,25));c.stroke()
    poly([P(0,0,1),P(1,0,1),P(1,0,0),P(1,1,0),P(0,1,0),P(0,1,1)],BG)
    for i in range(2):
        for j in range(2):
            a,b,d,e=(i+.045)/2,(i+.955)/2,(j+.045)/2,(j+.955)/2
            poly([P(a,d,1),P(b,d,1),P(b,e,1),P(a,e,1)],WH if i+j==2 else top)
            poly([P(a,1,d),P(b,1,d),P(b,1,e),P(a,1,e)],left)
            poly([P(1,a,d),P(1,b,d),P(1,b,e),P(1,a,e)],right)
    box(0,232,W,88,BG);box(0,228,W,5,top)
    color(WH);c.new_sub_path()
    for x,y,a in((126,256,-90),(126,282,0),(18,282,90),(18,256,180)):
        c.arc(x,y,6,math.radians(a),math.radians(a+90))
    c.close_path();c.fill();f.flush()
    i=Image.frombuffer('RGB',(W*S,H*S),bytes(f.get_data()),'raw','BGRX',f.get_stride(),1).copy()
    d=ImageDraw.Draw(i)
    d.text((72*S,269.5*S),'TILE UI',BG,ImageFont.truetype(INTER+'/Inter-ExtraBold.otf',26*S),anchor='mm')
    d.text((228*S,269.5*S),'Starting...',(140,144,150),sans(12.8*S),anchor='rm')
    return i.resize((W,H),Image.LANCZOS)

def splash_sideways(theme):
    """Start-up picture for 320 x 240, like the sideways print screen."""
    tall=splash(theme);i=Image.new('RGB',(320,240),BG)
    i.paste(tall.crop((16,0,224,228)),(0,4));i.paste(tall.crop((16,0,224,4)),(0,0))
    d=ImageDraw.Draw(i);d.rectangle((0,232,319,239),fill={'orange':(255,106,16),'green':(120,200,40)}[theme])
    S=3;b=Image.new('RGB',(112*S,232*S),BG);e=ImageDraw.Draw(b)
    e.rounded_rectangle((6*S,92*S,106*S,126*S),6*S,fill=WH)
    e.text((56*S,109.5*S),'TILE UI',BG,ImageFont.truetype(INTER+'/Inter-ExtraBold.otf',22*S),anchor='mm')
    e.text((56*S,146*S),'Starting...',(140,144,150),sans(12.8*S),anchor='mm')
    i.paste(b.resize((112,232),Image.LANCZOS),(208,0));return i
