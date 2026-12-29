from menus import *
T=(('print','Print'),('preheat','Preheat'),('load','Filament'),('move','Control'),('settings','Settings'),('info','Info'))
DK=(36,38,42)
def cube(s,cx,cy,q,c=((255,140,60),OR,(150,64,8))):
    k=4;L=Image.new('RGBA',(int(q*2.6)*k,int(q*2.6)*k));d=ImageDraw.Draw(L);o=q*1.3
    for p,f in zip((((0,-q),(q,-q/2),(0,0),(-q,-q/2)),((-q,-q/2),(0,0),(0,q),(-q,q/2)),((q,-q/2),(0,0),(0,q),(q,q/2))),c):d.polygon([((o+a)*k,(o+b)*k) for a,b in p],f)
    L=L.resize((int(q*2.6),int(q*2.6)),Image.LANCZOS);s.i.paste(L,(int(cx-o),int(cy-o)),L)
def cell(s,x,y,w,h,n,l,on,sty='in',z=30,col=OR):
    bg=(col if on else DK);fg=BK if on else WH;rr(s,(x,y,x+w,y+h),7,bg)
    ac=(BK if col==OR else OR) if on else OR
    if sty=='in':ic(s,x+8,y+8,n,z,bg,fg,ac);s.t(x+10,y+h-13,l,14,fg)
    elif sty=='row':ic(s,x+8,y+(h-z)//2,n,z,bg,fg,ac);s.t(x+z+17,y+h/2,l,14,fg)
    else:ic(s,x+(w-z)//2,y+(h-z)//2,n,z,bg,fg,ac)
def hd(s):head(s,'home','Ender-3 V3 SE')
def a(w,h):      # big tiles, label inside
    s=S(w,h);hd(s);c,r=(3,2) if w>h else (2,3);g=6;W=(w-12-g*(c-1))//c;H=(h-28-24-g*(r-1)-4)//r
    for k,(n,l) in enumerate(T):cell(s,6+k%c*(W+g),29+k//c*(H+g),W,H,n,l,k==0,z=38)
    foot(s);return s.i
def b(w,h):      # Print is the big one, with the last model
    s=S(w,h);hd(s);wide=w>h;R=T[1:]
    x,y,W,H=(6,29,128,185) if wide else (6,29,228,112);rr(s,(x,y,x+W,y+H),8,OR)
    cb=((255,255,255),(214,214,214),(150,150,150))
    if wide:cube(s,x+W//2,y+70,38,cb);s.t(x+12,y+H-44,'Print',20,BK,wg=700);s.t(x+12,y+H-22,'Last: benchy',12,BK)
    else:cube(s,x+176,y+56,36,cb);s.t(x+14,y+42,'Print',24,BK,wg=700);s.t(x+14,y+68,'Last: benchy',13,BK)
    if wide:
        for k,(n,l) in enumerate(R):cell(s,140,int(29+k*37.8),174,34,n,l,False,'row',22)
    else:
        for k,(n,l) in enumerate(R):
            cell(s,6+k%2*117,147+k//2*49,228 if k==4 else 111,44,n,l,False,'row',24)
    foot(s);return s.i
def c(w,h):      # icons in one bar, printer state fills the rest
    s=S(w,h);hd(s);wide=w>h
    if wide:
        rr(s,(6,29,314,140),8,DK);cube(s,66,85,38,((130,136,142),(92,98,104),(62,68,74)))
        s.t(128,54,'Ready',22,WH,wg=700);s.t(128,80,'PLA Black, 640g left',13,SI);s.t(128,101,'Last: benchy, 47m',13,SI);y=147;z=46;g=6.4
    else:
        rr(s,(6,29,234,160),8,DK);cube(s,54,94,34,((130,136,142),(92,98,104),(62,68,74)))
        s.t(104,66,'Ready',22,WH,wg=700);s.t(104,92,'PLA Black 640g',13,SI);s.t(104,113,'Last: benchy',13,SI)
    if wide:
        for k,(n,l) in enumerate(T):cell(s,int(6+k*52.4),y,z,z,n,l,k==0,'mid',30)
        s.t(w/2,205,'Print',14,OR,'mm')
    else:
        for k,(n,l) in enumerate(T):cell(s,6+k%3*77,167+k//3*54,74,49,n,l,k==0,'mid',30)
        s.t(w/2,284,'Print',14,OR,'mm')
    foot(s);return s.i
def d(w,h):      # isometric tiles like the logo
    s=S(w,h);hd(s);wide=w>h;q=(37,18) if wide else (36,18);dx=100 if wide else 78;dy=82 if wide else 98
    for k,(n,l) in enumerate(T):
        cx=w//2+(k%3-1)*dx;cy=(66 if wide else 96)+k//3*dy;on=k==0;top=OR if on else (74,80,86);up=10 if on else 0
        m=Image.new('L',(w*4,h*4));
        def poly(p,f):
            m=Image.new('L',(w*4,h*4));ImageDraw.Draw(m).polygon([(a*4,b*4) for a,b in p],255);s.i.paste(f,(0,0,w,h),m.resize((w,h),Image.LANCZOS))
        X,Y=q;c0=cy+10-up;t=9+up
        poly(((cx-X,c0),(cx,c0+Y),(cx,c0+Y+t),(cx-X,c0+t)),(176,74,10) if on else (50,55,60));poly(((cx+X,c0),(cx,c0+Y),(cx,c0+Y+t),(cx+X,c0+t)),(120,50,6) if on else (36,40,44))
        poly(((cx,c0-Y),(cx+X,c0),(cx,c0+Y),(cx-X,c0)),top)
        z=112;i=icon(n,z,z,(255,255,255),(0,0,0),(255,255,255),.05).convert('L');W,H=X*2,Y*2
        # tilt the icon onto the tile
        k4=4;aa=i.transform((W*k4,H*k4),Image.AFFINE,(z/(W*k4),z/(H*k4),-z/2,-z/(W*k4),z/(H*k4),z/2),Image.BICUBIC).resize((W,H),Image.LANCZOS) if n!='load' else None
        if aa is None:
            t0=Image.new('RGB',(z,z));o=S(z,z);ic(o,0,0,'load',z,BK,WH,WH);j=o.i.convert('L');aa=j.transform((W*k4,H*k4),Image.AFFINE,(z/(W*k4),z/(H*k4),-z/2,-z/(W*k4),z/(H*k4),z/2),Image.BICUBIC).resize((W,H),Image.LANCZOS)
        s.i.paste(BK if on else WH,(cx-X,c0-Y),aa);s.t(cx,cy+46,l,13,OR if on else WH,'mm')
    foot(s);return s.i
from drawing import icon
items=[]
N=(('A: big tiles, name inside',a),('B: Print is the big one',b),('C: printer first',c),('D: 3D tiles',d))
sheet([(n,f(320,240)) for n,f in N],2,2,'Tile UI 2.0: main screen, four ideas (sideways)','main-sideways.png')
sheet([(n,f(240,320)) for n,f in N],4,2,'Tile UI 2.0: main screen, four ideas (upright)','main-upright.png')
sheet([('Sideways',b(320,240))],1,2,'Tile UI 2.0 main screen','chosen-sideways.png')
sheet([('Upright',b(240,320))],1,2,'Tile UI 2.0 main screen','chosen-upright.png')
