"""Solid models: whole, in the middle, without gaps, and filled from below."""
import array,json,os,struct,sys,tempfile,zlib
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
            for W,H in((240,230),(320,160)):
                f=tempfile.mktemp();open(f,'w').write(cube(size,cx,cy,sign));L.render(f,f+'.out',0.,230.,230.,W,H);d=open(f+'.out','rb').read();os.unlink(f);os.unlink(f+'.out')
                n=struct.unpack('>I',d[:4])[0];head=json.loads(d[4:4+n]);parts=[];at=4+n
                for z in head['parts']:parts.append(zlib.decompress(d[at:at+z]));at+=z
                im=parts[0];born=array.array('H');born.frombytes(parts[1]);born.byteswap() if sys.byteorder=='big' else None
                what=(size,cx,sign,W);assert (head['width'],head['height'])==(W,H) and len(im)==len(born)==W*H,what
                body=[(i%W,i//W) for i,v in enumerate(im) if v>=L.MODEL];xs=[c[0] for c in body];ys=[c[1] for c in body];a0,a1,b0,b1=min(xs),max(xs),min(ys),max(ys)
                plate=[(i%W,i//W) for i,v in enumerate(im) if v];px=[c[0] for c in plate];py=[c[1] for c in plate]
                assert min(px)>=1 and max(px)<=W-2 and min(py)>=1 and max(py)<=H-2,(what,'cut off')
                assert abs((min(px)+max(px)+1)/2-W/2)<=4 and abs((min(py)+max(py)+1)/2-H/2)<=6,(what,'not in the middle',min(py),max(py))
                assert max(max(px)-min(px)+8-W,max(py)-min(py)+8-H)>=-16 or head['scale']>=L.MAX_SCALE,(what,'too small')
                # no gap: each row of the model is one run, the top face has one tone
                rows={}
                for x,y in body:rows.setdefault(y,[]).append(x)
                assert sorted(rows)==list(range(b0,b1+1)),(what,'gap')
                for y,row in rows.items():assert len(row)==row[-1]-row[0]+1,(what,'gap',y)
                face=[(x,y) for x,y in body if im[y*W+x]==L.MODEL+2];assert len(face)>=.9*sum(1 for x,y in body if y<=b0+(a1-a0)/2*L.TILT*.9),(what,'top')
                # each column of the walls is printed from the bottom to the top
                for x in range(a0+3,a1-2,5):
                    c=[born[y*W+x] for y in range(b1,b0-1,-1) if im[y*W+x]>=L.MODEL and im[y*W+x]!=L.MODEL+2];assert all(b>=a-1 for a,b in zip(c,c[1:])),(what,'order',x,c)
                assert min(born[y*W+x] for x,y in body)<=2 and max(born[y*W+x] for x,y in body)==len(head['layers'])-1,what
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
