import mock as A
from mock import S,WH,OR,BK,GR,sans,sheet,ic
from PIL import Image,ImageDraw
TI=(91,91,91);SI=(192,192,192);BT=(128,128,128);LI=(58,58,58)
def rr(s,b,r,c):                       # smooth corners
    x0,y0,x1,y1=map(int,b);k=4;m=Image.new('L',((x1-x0)*k,(y1-y0)*k));ImageDraw.Draw(m).rounded_rectangle((0,0,m.width-1,m.height-1),r*k,255)
    s.i.paste(c,(x0,y0,x1,y1),m.resize((x1-x0,y1-y0),Image.LANCZOS))
def head(s,icn,title):
    s.ic(8,5,icn,18);s.t(32,14,title.upper(),12,wg=700);s.m(s.w-8,14,'14:40',a='r',cw=7,sz=12)
def foot(s,noz='24/0',bed='23/0',sp='100%'):
    y=s.h-22;c=s.w/3
    for k,(n,t) in enumerate((('nozzle',noz),('bed',bed),('speed',sp))):
        s.ic(int(c*k)+8,y+1,n,17);s.m(int(c*k)+29,y+10,t,cw=7,sz=12)
def switch(s,x,y,on,foc):
    fg,bg=(BK,WH) if foc else (WH,BK)
    if not on:fg=(120,120,120)
    rr(s,(x,y,x+32,y+16),8,fg);cx=x+24 if on else x+8;m=ImageDraw.Draw(s.i);m.ellipse((cx-5,y+3,cx+5,y+13),bg)
def menu(w,h,icn,title,rows,sel,top=0,edit=False,**f):
    s=S(w,h);head(s,icn,title);rh=31;y=28;n=(h-24-y)//rh
    for k,r in enumerate(rows[top:top+n]):
        r=(list(r)+[None])[:3];on=k+top==sel;x1=w-8 if len(rows)>n else w-4
        if on:rr(s,(4,y,x1,y+rh-1),5,WH)
        elif k+top!=sel-1 and k<min(n,len(rows)-top)-1:s.d.line((36,y+rh-1,x1-8,y+rh-1),LI)
        fg=BK if on else WH;s.ic(10,y+5,r[0],20,WH if on else BK,fg,OR);s.t(38,y+15,r[1],15,fg)
        if r[2]=='>':s.d.line([(x1-15,y+9),(x1-9,y+15),(x1-15,y+21)],fg if on else GR,2)
        elif r[2] in('on','off'):switch(s,x1-40,y+7,r[2]=='on',on)
        elif r[2]:s.m(x1-8,y+15,r[2],OR if on and edit else fg if on else SI,'r')
        y+=rh
    if len(rows)>n:
        H=n*rh;a=28+H*top//len(rows);s.d.rectangle((w-4,a,w-2,a+H*n//len(rows)),SI)
    foot(s,**f);return s.i
def home(w,h):
    s=S(w,h);head(s,'home','Ender-3 V3 SE');wide=w>h
    T=(('print','Print'),('preheat','Preheat'),('load','Filament'),('move','Control'),('settings','Settings'),('info','Info'))
    t=60 if wide else 62;gx=34 if wide else 13;gy=24 if wide else 28;x0=(w-3*t-2*gx)//2;y0=34 if wide else 46
    for k,(n,l) in enumerate(T):
        x=x0+k%3*(t+gx);y=y0+k//3*(t+gy);bg=WH if k==0 else TI;rr(s,(x,y,x+t,y+t),5,bg);z=44
        ic(s,x+(t-z)//2,y+(t-z)//2,n,z,bg,BK if k==0 else WH,OR);s.t(x+t/2,y+t+11,l,13,WH,'mm')
    if wide:s.m(w//2,209,'PLA Black 640g',GR,'c',7,12)
    else:s.t(w/2,248,'Printer ready',13,GR,'mm');s.m(w//2,270,'PLA Black  640g',a='c')
    foot(s);return s.i
def buttons(s,b,sel):
    w=s.w;y=s.h-36;g=5;bw=(w-10-g*(len(b)-1))/len(b)
    for k,t in enumerate(b):
        x=5+k*(bw+g);rr(s,(x,y,x+bw,y+30),7,OR if k==sel else BT);s.t(x+bw/2,y+15,t,14 if s.w>s.h or len(b)<3 else 13,BK if k==sel else WH,'mm')
def prompt(w,h,title,lines,b,sel,icn=None,frac=None):
    s=S(w,h);s.t(12,20,title,17,OR,wg=700);s.d.rectangle((12,34,w-13,35),TI);x=12;y=58
    if icn:s.ic(12,48,icn,46);x,y=(72,60) if w>h else (12,116)
    for l in lines:s.t(x,y,l,14);y+=21
    if frac is not None:
        by=h-66;s.d.rectangle((12,by,w-13,by+7),TI);s.d.rectangle((12,by,12+int((w-25)*frac),by+7),OR)
    buttons(s,b,sel);return s.i
B=A.B;P=A.P
def z_offset(w,h):
    s=S(w,h);head(s,'z','Z offset');c=w//2;y=100 if w>h else 130
    s.t(c+22,y,'-0.050',36,a='mm',wg=700);s.t(c+22,y+30,'mm',14,SI,'mm')
    x=38;t=y-48;s.d.line((x,t,x,t+100),WH)
    for k in range(5):s.d.line((x-(5 if k%2==0 else 3),t+k*25,x+(5 if k%2==0 else 3),t+k*25),WH)
    s.d.rectangle((x-9,t+52,x+9,t+54),OR)
    for k,v in enumerate(('+1','0','-1')):s.m(x-12,t+k*50,v,SI,'r',6,11)
    for q in(-1,1):
        X=w-28;Y=y+q*16;s.d.polygon([(X-9,Y),(X+9,Y),(X,Y+q*11)],OR if q>0 else WH)
    s.t(c,y+66,'Turn to move the nozzle',12,SI,'mm')
    s.t(c,y+82,'Click to save',12,SI,'mm');foot(s,**P);return s.i
def allof(w,h):return [
 ('Main screen',home(w,h)),('Control',menu(w,h,'move','Control',A.con,2)),('Tune: choosing a row',menu(w,h,'tune','Tune',A.tun,2,**P)),
 ('Tune: changing the value',menu(w,h,'tune','Tune',[*A.tun[:2],('speed','Speed','115%'),*A.tun[3:]],2,edit=True,noz='215/215',bed='60/60',sp='115%')),
 ('Settings',menu(w,h,'settings','Settings',A.sett,4)),('Z offset',z_offset(w,h)),
 ('Question',prompt(w,h,'Stop the print?',['benchy_PLA','67% done, 28m left'],['Keep printing','Stop'],0,'info')),
 ('Warning',prompt(w,h,'Wrong filament?',['The file is for PETG,','the spool is PLA Black.'],['Change','Print','Back'],0,'warn')),
 ('Working',prompt(w,h,'Load filament',['Heating the nozzle','120 / 200 °C'],['Cancel'],0,'nozzle',.6))]
if __name__=="__main__":sheet(allof(320,240),3,2,'Tile UI 2.0: menus (sideways)','menus-sideways.png')
if __name__=="__main__":sheet(allof(240,320),5,2,'Tile UI 2.0: menus (upright)','menus-upright.png')
