"""The beeper: what is sent to the mainboard, and when the screen makes a sound."""
import os
here=os.path.dirname(os.path.abspath(__file__));__file__=os.path.join(here,'test_screens.py')
src=open(__file__).read();exec(src[:src.index("import extras.e3v3se_ui as U")])
import extras.e3v3se_ui as U
sent=[];setup=[];build=[]
class Mcu:
    def create_oid(s):return 7
    def add_config_cmd(s,c,is_init=False,on_restart=False):setup.append((c,on_restart))
    def register_config_callback(s,f):build.append(f)
    def alloc_command_queue(s):return 'queue'
    def lookup_command(s,f,cq=None):assert f=='update_digital_out oid=%c value=%c' and cq=='queue';return s
    def estimated_print_time(s,t):return t-9000
    def print_time_to_clock(s,t):return round(t*1000)
    def send(s,d,minclock=0,reqclock=0):assert d[0]==7 and minclock==reqclock;sent.append((d[1],minclock))
for invert in(0,1):
    ob['pins']=O(lookup_pin=lambda pin,can_invert=False,i=invert:{'chip':Mcu(),'pin':pin,'invert':i})
    setup.clear();build.clear();b=U.Beeper(Pr(),'PB0');b.play((5,));assert not sent # not connected yet
    assert setup==[('config_digital_out oid=7 pin=PB0 value=%d default_value=%d max_duration=0'%(invert,invert),False),('update_digital_out oid=7 value=%d'%invert,True)]
    build[0]();t=round((RE.t-9000)*1000)
    b.play((50,20,50));b.play((4,),False);b.play((30,)) # the click is left out, the next beep waits
    assert [(v^invert,c-t) for v,c in sent]==[(1,0),(0,50),(1,70),(0,120),(1,220),(0,250)],sent
    for _ in range(99):b.play((400,))
    assert b.until<RE.t+4 and sent[-1][0]==invert;sent.clear();RE.t+=9
# every sound ends with the beeper off
ob['pins']=O(lookup_pin=lambda pin,can_invert=False:{'chip':Mcu(),'pin':pin,'invert':0})
for name,lengths in U.SOUNDS.items():
    build[-1];assert len(lengths)%2,name
# the screens: which sound comes when
heard=[];RE.register_timer(lambda e:None)
ui=U.E3v3seUI.__new__(U.E3v3seUI);ui.settings={'sounds':'all'};ui.beeper=O(play=lambda l,wait=True:heard.append((l,wait)))
names={v:k for k,v in U.SOUNDS.items()};take=lambda:([names.get(l,l) for l,_ in heard],heard.clear())[0]
ui.reactor=RE;ui._now=RE.monotonic;ui.stopping=False;ui.hold=None;ui.popups=U.Popups();ui.is_dimmed=False;ui.checkkey=None;ui.ManualProbeProcess,ui.IconFinder=1,2
ui.last_input=0;ui.intro=None;ui.started=True;ui.refresh=lambda:None;ui.printer=Pr();ui.show=lambda s:setattr(ui,'screen',s);ui.Goto_MainMenu=lambda:None
ui.screen=U.Screen('menu','screen','settings',[U.Row('ok','ok'),U.Row('ok','ok')])
ui.key_event('down',0.);assert take()==['turn'];ui.key_event('down',0.);assert take()==[] # the end of the list
ui.key_event('click',0.);assert take()==['click']
ui.show_popup('x',badge='error');assert take()==['error'];ui.show_popup('x',badge='warn');assert take()==['warn'];ui.show_popup('x');assert take()==[]
ui._release=lambda:None;ui._emergency_stop=lambda:None;ui._begin_hold();RE.run(3);assert take()==['hold']*3
class Cmd:
    def __init__(s,**k):s.k=k
    def get_int(s,n,d,minval=0,maxval=0):return s.k.get(n,d)
    def get_float(s,n,d):return s.k.get(n,d)
    def respond_info(s,t):pass
ui.cmd_M300(Cmd(P=200));ui.cmd_M300(Cmd(P=99999));ui.cmd_M300(Cmd(S=0.));ui.cmd_M300(Cmd());assert take()==[(200,),(2000,),(100,)]
ui.cmd_SOUND_TEST(Cmd());RE.run(30);assert take()==list(U.SOUNDS);ui.cmd_SOUND_TEST(Cmd(CLICK=8));RE.run(9);assert take()==[(8,)]*10
ui.settings['sounds']='events';ui.key_event('up',0.);ui.key_event('click',0.);assert take()==[];ui.show_popup('x',badge='error');assert take()==['error']
ui.settings['sounds']='off';ui.show_popup('x',badge='error');ui.cmd_M300(Cmd());assert take()==[]
ui.settings['sounds']='all';ui.beeper.play=lambda *a:1/0;ui._sound('done') # a problem with the sound never stops anything
ui.beeper=None;ui._sound('done')
print('sound OK')
