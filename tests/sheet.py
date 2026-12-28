"""Put screenshots side by side: sheet.py OUT.png COLUMNS "name" "name" ..."""
import glob,os,sys
from PIL import Image,ImageDraw,ImageFont
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def sheet(out,columns,names,accent='orange',zoom=1.25):
    files={os.path.basename(f)[3:-4]:f for f in glob.glob(f'{ROOT}/build/screens-{accent}{"-sideways"*(os.environ.get("LAYOUT")=="sideways")}/*.png')}
    font=ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf',16)
    rows=-(-len(names)//columns);S=Image.new('RGB',(columns*256+16,rows*354+10),(92,96,104));d=ImageDraw.Draw(S)
    for n,name in enumerate(names):
        x=16+n%columns*256;y=8+n//columns*354;d.text((x,y),name,'white',font);S.paste(Image.open(files[name]),(x,y+22))
    S.resize((int(S.width*zoom),int(S.height*zoom)),Image.LANCZOS).save(out)
if __name__=='__main__': sheet(sys.argv[1],int(sys.argv[2]),sys.argv[3:],os.environ.get('ACCENT','orange'))
