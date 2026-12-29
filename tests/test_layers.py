"""Close views: solid tops without gaps, model in the middle at every zoom."""
import json,os,struct,sys,tempfile,zlib
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));sys.path.insert(0,ROOT+'/klipper')
import e3v3se_layers as L
def cube(size,cx,cy,sign):
    out=[];h=size/2;i=h-.45
    for n in range(1,int(min(size,20)/.4)+1):
        out+=[f'G1 Z{n*.4:.2f}','G92 E0',';TYPE:Outer wall',f'G0 X{cx-h} Y{cy-h}']
        for k,(x,y) in enumerate(((h,-h),(h,h),(-h,h),(-h,-h))):out.append(f'G1 X{cx+x} Y{cy+y} E{k+1}')
        out.append(';TYPE:Top surface');e=5;c=-size
        while c<size:
            a,b=max(-i,c-i),min(i,c+i)
            if b>a:out+=[f'G0 X{cx+a:.3f} Y{cy+sign*(c-a):.3f}',f'G1 X{cx+b:.3f} Y{cy+sign*(c-b):.3f} E{e}'];e+=1
            c+=.45*2**.5
    return '\n'.join(out)+'\n'
for size in(10,20,24,30,40,60):
    for cx,cy in((115,115),(60,171.3)):
        for sign in(1,-1):
            f=tempfile.mktemp();open(f,'w').write(cube(size,cx,cy,sign));L.render(f,f+'.out',0.,230.,230.);d=open(f+'.out','rb').read()
            n=struct.unpack('>I',d[:4])[0];head=json.loads(d[4:4+n]);_,o,z=head['frames'][-1];im=zlib.decompress(d[4+n:][o:o+z]);W=head['width'];os.unlink(f);os.unlink(f+'.out')
            cells=[(i%W,i//W) for i,v in enumerate(im) if 0<v<L.BED];xs=[c[0] for c in cells];ys=[c[1] for c in cells]
            if head['grid']:
                assert abs((min(xs)+max(xs)+1)/2-120)<=(1.5 if cx==cy else 5.5) and abs((min(ys)+max(ys)+1)/2-113)<=6,(size,min(xs),max(xs),min(ys),max(ys))
            # every row of the top face is one run, and no top color shows on the walls
            colour=L.PRINTED+L.LEVEL[L.TOP];rows={y:[x for x,yy in cells if yy==y and im[y*W+x]==colour] for y in range(min(ys),max(ys)+1)}
            face=[y for y in rows if rows[y]]
            assert face and all(len(rows[y])==rows[y][-1]-rows[y][0]+1 for y in face),(size,sign,head['zoom'],'gap in the top')
            assert face[-1]-face[0]<=(max(xs)-min(xs))*.52+2,(size,sign,head['zoom'],'top color on a wall')
# the clock: pictures and settings do not count, slow layers count more
def clock(lines):
    f=tempfile.mktemp();open(f,'w').write('\n'.join(lines)+'\n');r=L.parse(f);os.unlink(f);return r[-1],r[-2]
box=lambda n,speed:[f'G1 Z{n*.2:.1f} F600',';TYPE:Outer wall']+[f'G1 X{100+20*(k&1)} Y{100+n*.01+k*.4:.2f} E{(n*50+k+1)*.1:.1f} F{speed}' for k in range(50)]
body=['M83','G28']+['; thumbnail '+'A'*60]*300+['M82']+sum((box(n,1200 if n<=10 else 6000) for n in range(1,21)),[])
c,layers=clock(body+['; setting = 1']*3000)
assert c==sorted(c) and [v for _,v in c]==sorted(v for _,v in c) and c[0][1]==0 and c[-1][1]==1.
assert c[-1][0]<sum(len(l)+1 for l in body)+5
at=max(v for p,v in c if p<=layers[10][2]);assert .78<at<.88,at
c,_=clock(['M73 P%d R%d'%(k*10,20-2*k) if k<11 else '' for k in range(11)]+body);assert len(c)==11 and c[3][1]==.3
c,_=clock(['M73 L1']*20+body);assert c[-1][1]==1. and len(c)>50
print('layers OK')
