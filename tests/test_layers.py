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
print('layers OK')
