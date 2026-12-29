import os,sys;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../tools'))
from drawing import icon,sans,OR,WH,GR,PN,LN,BG
from PIL import Image,ImageDraw
BK=(0,0,0)
class S:
    def __init__(s,w,h):s.w,s.h=w,h;s.i=Image.new('RGB',(w,h));s.d=ImageDraw.Draw(s.i)
    def t(s,x,y,t,sz=14,c=WH,a='lm',wg=600):s.d.text((x,y),t,c,sans(sz,wg),anchor=a)
    def m(s,x,y,t,c=WH,a='l',cw=8,sz=13):          # text the display draws itself: fixed cells
        if a=='r':x-=cw*len(t)
        if a=='c':x-=cw*len(t)//2
        for k,ch in enumerate(t):s.d.text((x+k*cw+cw/2,y),ch,c,sans(sz),anchor='mm')
    def ic(s,x,y,n,z=20,bg=BK,fg=WH,ac=OR):s.i.paste(icon(n,z,z,fg,bg,ac,.1),(x,y))
    def bar(s,x,y,w,f,h=6):s.d.rectangle((x,y,x+w-1,y+h-1),PN);s.d.rectangle((x,y,x+int(w*f)-1,y+h-1),OR)
    def btn(s,x,y,w,t,on,h=30):
        s.d.rectangle((x,y,x+w-1,y+h-1),OR if on else PN);s.t(x+w/2,y+h/2,t,14,BK if on else WH,'mm')
def head(s,ic,title):
    s.ic(8,4,ic);s.t(35,15,title,15,wg=700);s.m(s.w-8,15,'14:40',a='r');s.d.rectangle((0,30,s.w,31),OR)
def foot(s,noz='24/0',bed='23/0',sp='100%'):
    y=s.h-26;s.d.line((0,y,s.w,y),LN);c=s.w/3
    for k,(n,t) in enumerate((('nozzle',noz),('bed',bed),('speed',sp))):
        s.ic(int(c*k)+8,y+5,n,18);s.m(int(c*k)+30,y+14,t,cw=7,sz=12)
def menu(w,h,ic,title,rows,sel,top=0,edit=False,**f):
    s=S(w,h);head(s,ic,title);n=(h-58)//30;y=33
    for k,r in enumerate(rows[top:top+n]):
        r=(list(r)+[None])[:3];on=k+top==sel
        if on:s.d.rectangle((0,y,w-1,y+29),OR)
        elif k+top!=sel-1:s.d.line((8,y+29,w-9,y+29),(40,40,40))
        fg=BK if on else WH;s.ic(8,y+5,r[0],20,OR if on else BK,fg,fg if on else OR);s.t(36,y+15,r[1],14,fg)
        if r[2]=='>':
            s.d.line([(w-17,y+10),(w-12,y+15),(w-17,y+20)],fg if on else GR,2)
        elif r[2] in('on','off'):
            o=r[2]=='on';x=w-42;s.d.rounded_rectangle((x,y+7,x+30,y+22),7,(BK if on else OR) if o else (70,70,70));cx=x+22 if o else x+7;s.d.ellipse((cx-5,y+10,cx+5,y+20),WH)
        elif r[2]:s.m(w-10,y+15,r[2],fg if on else GR,'r')
        y+=30
    if len(rows)>n:
        H=n*30;s.d.rectangle((w-3,33,w-1,33+H),PN);s.d.rectangle((w-3,33+H*top//len(rows),w-1,33+H*(top+n)//len(rows)),GR)
    foot(s,**f);return s.i
def home(w,h):
    s=S(w,h);head(s,'home','Ender-3 V3 SE');wide=w>h
    T=(('print','Print'),('preheat','Preheat'),('load','Filament'),('move','Control'),('settings','Settings'),('info','Info'))
    tw,th,gx,gy=(92,52,11,23) if wide else (64,64,8,26)
    x0=(w-3*tw-2*gx)//2;y0=38 if wide else 44
    for k,(n,l) in enumerate(T):
        x=x0+k%3*(tw+gx);y=y0+k//3*(th+gy);s.d.rectangle((x,y,x+tw-1,y+th-1),PN)
        z=40 if wide else 44;ic(s,x+(tw-z)//2,y+(th-z)//2,n,z,PN)
        if k==0:s.d.rectangle((x,y,x+tw-1,y+th-1),None,OR,2)
        s.t(x+tw/2,y+th+11,l,13,OR if k==0 else WH,'mm')
    if wide:s.m(w//2,199,'Ready  -  PLA Black 640g',GR,'c',7,12)
    else:s.t(w/2,254,'Printer ready',13,GR,'mm');s.m(w//2,276,'PLA Black  640g',a='c')
    foot(s);return s.i
def ic(s,x,y,n,z,bg,fg=WH,ac=OR):
    if n=='load':
        d=s.d;c=x+z/2;d.line((c,y+z*.15,c,y+z*.6),ac,3);d.line([(c-z*.17,y+z*.44),(c,y+z*.62),(c+z*.17,y+z*.44)],ac,3)
        d.line([(x+z*.18,y+z*.6),(x+z*.18,y+z*.82),(x+z*.82,y+z*.82),(x+z*.82,y+z*.6)],fg,3)
    elif n=='warn':
        S4=4;i=Image.new('RGB',(z*S4,z*S4),bg);d=ImageDraw.Draw(i);q=z*S4
        d.polygon([(q*.5,q*.1),(q*.95,q*.9),(q*.05,q*.9)],ac);d.line((q*.5,q*.38,q*.5,q*.63),BK,int(q*.09));d.ellipse((q*.45,q*.71,q*.55,q*.81),BK)
        s.i.paste(i.resize((z,z),Image.LANCZOS),(x,y))
    else:s.i.paste(icon(n,z,z,fg,bg,ac,.1),(x,y))
S.ic=lambda s,x,y,n,z=20,bg=BK,fg=WH,ac=OR:ic(s,x,y,n,z,bg,fg,ac)
def value(w,h,icn,title,num,unit,lo,hi,frac,now,old,**f):
    s=S(w,h);head(s,icn,title);c=w/2;y=95 if w>h else 125
    fb=sans(62,700);nw=s.d.textlength(num,fb);uw=s.d.textlength(unit,sans(24));x=c-(nw+uw)/2
    s.d.text((x,y),num,WH,fb,anchor='lm');s.t(x+nw+3,y-12,unit,24,GR)
    by=y+46;s.bar(20,by,w-40,frac,8);kx=20+int((w-40)*frac);s.d.rectangle((kx-3,by-5,kx+3,by+12),WH)
    s.m(20,by+24,lo,GR);s.m(w-20,by+24,hi,GR,'r');s.m(w//2,by+24,now,a='c')
    s.t(c,h-42 if w>h else h-52,'Turn: change   Click: OK',12,GR,'mm');foot(s,**f);return s.i
def pop(w,h,icn,title,lines,btns,sel,col=OR,frac=None,**f):
    s=S(w,h);wide=w>h;s.d.rectangle((0,0,w,5),col)
    if wide:s.ic(18,28,icn,48,ac=col);x=82;y=36;s.t(x,y,title,18,wg=700);y+=30;a='l'
    else:s.ic(w//2-28,36,icn,56,ac=col);x=w//2;y=118;s.t(x,y,title,18,a='mm',wg=700);y+=32;a='c'
    for l in lines:s.m(x,y,l,(205,205,205),a,7,12);y+=20
    if frac is not None:s.bar(20,h-74 if wide else h-104,w-40,frac,10)
    if btns:
        if wide:
            g=8;bw=(w-16-g*(len(btns)-1))//len(btns)
            for k,b in enumerate(btns):s.btn(8+k*(bw+g),h-42,bw,b,k==sel,34)
        else:
            for k,b in enumerate(btns):s.btn(12,h-12-38*(len(btns)-k)+4,w-24,b,k==sel,34)
    return s.i
B=('back','Back');P=dict(noz='215/215',bed='60/60')
pre=[B,('preheat','PLA','200/60'),('preheat','PETG','230/80'),('preheat','TPU','220/50'),('cool','Cooldown')]
con=[B,('nozzle','Temperature and fan','>'),('home','Auto home'),('move','Move axis','>'),('z','Z offset','-0.05'),('macro','Level the bed'),('motor','Disable motors'),('macro','Macros','>')]
tun=[B,('load','Change filament'),('speed','Speed','100%'),('nozzle','Nozzle','215'),('bed','Bed','60'),('cool','Fan','100%'),('z','Z offset','-0.05'),('speed','Flow','100%'),('pause','Pause at a layer','>'),('info','Info','>')]
sett=[B,('home','Screen and sound','>'),('load','Filament and spool','>'),('z','Print sheet','Smooth'),('print','Show the layers','on'),('motor','Restart Klipper'),]
fil=[B,('load','Load filament'),('back','Unload filament'),('load','Change filament'),('nozzle','Purge'),('info','Spool','PLA 640g')]
def allof(w,h):return [
 ('Main screen',home(w,h)),('Control',menu(w,h,'move','Control',con,1)),('Tune, while printing',menu(w,h,'tune','Tune',tun,2,**P)),
 ('Filament',menu(w,h,'load','Filament',fil,1)),('Settings',menu(w,h,'settings','Settings',sett,4)),
 ('Changing a value',value(w,h,'nozzle','Nozzle','215','°C','0','260',215/260,'Now 24','')),
 ('Question',pop(w,h,'stop','Stop the print?',['benchy_PLA','67% done, 28m left'],['Keep printing','Stop'],0)),
 ('Warning',pop(w,h,'warn','Wrong filament?',['The file is for PETG,','the spool is PLA Black.'],['Change','Print','Back'],0,(255,190,40))),
 ('Working',pop(w,h,'load','Load filament',['Heating the nozzle','120 / 200'],['Cancel'],0,frac=.6))]
def sheet(items,cols,z,title,out):
    w,h=items[0][1].size;w*=z;h*=z;g=26;rows=-(-len(items)//cols)
    o=Image.new('RGB',(cols*w+(cols+1)*g,70+rows*(h+46)+10),(92,96,106));d=ImageDraw.Draw(o);d.text((g,36),title,WH,sans(28,700),anchor='lm')
    for k,(n,i) in enumerate(items):
        x=g+k%cols*(w+g);y=70+k//cols*(h+46);d.text((x,y+14),n,WH,sans(20),anchor='lm');o.paste(i.resize((w,h),0),(x,y+32))
    o.save(out);print(o.size)
if __name__=='__main__':
    sheet(allof(320,240),3,2,'Tile UI 2.0 idea, sideways','tile-ui-2-sideways.png');sheet(allof(240,320),5,2,'Tile UI 2.0 idea, upright','tile-ui-2-upright.png')
