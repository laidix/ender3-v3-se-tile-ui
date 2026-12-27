"""Pause at a layer with Klipper's own file reader (virtual_sdcard)."""
import os,sys,importlib,threading
K=os.environ['KLIPPER']+'/klippy';sys.path.insert(0,K)
from unittest import mock
import extras.virtual_sdcard as V
import extras.e3v3se_ui as U
import tempfile
class Err(Exception):pass
def run(targets,fail=False,big=False):
    """Print a file; return the executed lines with '<PAUSE>' where it stopped."""
    done=[];lines=['G28']
    for l in range(6): lines+=[f'G1 Z{l}']+[f'G1 X{n} E{l}.{n} ; \u00e4' for n in range(400 if big else 5)]
    text='\n'.join(lines)+'\n';f=tempfile.NamedTemporaryFile('w',suffix='.gcode',delete=False,encoding='utf-8');f.write(text);f.close()
    class React:
        NOW=0.;NEVER=9e9
        def monotonic(s):return 0.
        def pause(s,t):return 0.
        def unregister_timer(s,t):pass
        def register_timer(s,cb,w=0):return cb
    class Mutex:
        def test(s):return False
    class Gcode:
        error=Err
        def get_mutex(s):return Mutex()
        def respond_raw(s,m):pass
        def run_script(s,script):
            if script=='PAUSE':
                if fail:raise Err('no PAUSE')
                done.append('<PAUSE>');card.do_pause();return
            done.append(script)
    card=V.VirtualSD.__new__(V.VirtualSD)
    card.reactor=React();card.gcode=Gcode();card.print_stats=mock.Mock();card.on_error_gcode=mock.Mock()
    card.sdcard_dirname=os.path.dirname(f.name);card.must_pause_work=False;card.cmd_from_sd=False
    card.next_file_position=0;card.file_position=0;card.work_timer=1
    card.current_file=open(f.name,'r',newline='',encoding='utf-8');card.file_size=len(text.encode())
    at={};pos=0
    for line in lines:
        if line.startswith('G1 X0 '):at[len(at)]=pos
        pos+=len(line.encode())+1
    hits=[];gate=U.PauseGate(card,hits.append);gate.path=f.name;gate.targets={n:at[n] for n in targets}
    for _ in range(10):
        card.work_handler(0.)
        if card.current_file is None:break
        card.must_pause_work=False;card.work_timer=1
    assert card.current_file is None,'print did not finish'
    os.unlink(f.name);assert [x for x in done if x!='<PAUSE>']==lines,'a line was lost or repeated'
    return done,hits,gate
for big in(False,True):
    done,hits,_=run([],big=big);assert hits==[] and '<PAUSE>' not in done
    done,hits,_=run([2,4],big=big);assert hits==[2,4]
    where=[done[i+1] for i,x in enumerate(done) if x=='<PAUSE>'];assert where==['G1 X0 E2.0 ; \u00e4','G1 X0 E4.0 ; \u00e4'],where
done,hits,gate=run([3],fail=True);assert hits==[] and not gate.targets
print('pause OK')
