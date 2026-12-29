from menus import *
NAMES=['parts','benchy_0.2mm_PLA','loading-bar-fidget-plate-3-pla_PLA','loading-bar-fidget-plate-4-pla_PLA',
       'spool_holder_right_0.28mm_PLA','temp_tower_190_230','fan_duct_v5_PETG','cable_clip_x8_PLA','hook_strong_PETG','drawer_40x60_PLA','phone_stand_PLA']
TIMES={2:'47m',3:'1h 12m'}
def files(w,h,sel,shift=0):
    s=S(w,h);head(s,'folder','Print');rh=30;y=28;n=(h-y)//rh;x1=w-8
    for k,name in enumerate(['Back',*NAMES][:n]):
        on=k==sel;fg=BK if on else WH;folder=k<2;x=38 if folder else 12
        if on:rr(s,(4,y,x1,y+rh-1),5,WH)
        elif k!=sel-1 and k<n-1:s.d.line((12,y+rh-1,x1-8,y+rh-1),LI)
        if folder:s.ic(10,y+5,'back' if k==0 else 'folder',20,WH if on else BK,fg)
        note=TIMES.get(k-1,'') if on else '';room=(x1-8-x-(len(note)*8+12 if note else 0))//8
        if k==0:s.t(x,y+15,name,15,fg)
        else:s.m(x,y+15,name[shift if on else 0:][:room],fg)
        if note:s.m(x1-8,y+15,note,OR,'r')
        if k==1 and not on:s.d.line([(x1-15,y+9),(x1-9,y+15),(x1-15,y+21)],GR,2)
        y+=rh
    H=n*rh;s.d.rectangle((w-4,28,w-2,28+H*n//(len(NAMES)+1)),SI);return s.i
if __name__=='__main__':
    for way,w,h in(('sideways',320,240),('upright',240,320)):
        sheet([('Selected file: with its print time',files(w,h,3)),('A moment later: the name scrolls',files(w,h,3,len(NAMES[2])-(23 if w>h else 13))),('Folder selected',files(w,h,1))],3,2,'Tile UI 2.0: file list',f'files-{way}.png')
