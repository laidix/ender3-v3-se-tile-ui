"""Every command must survive Klipper's own G-code parser."""
import os,sys
sys.path.insert(0,os.environ['KLIPPER']+'/klippy')
import gcode
class R:
    def mutex(s):return None
    def register_callback(s,*a):pass
class P:
    command_error=Exception
    def get_reactor(s):return R()
    def register_event_handler(s,*a):pass
    def get_start_args(s):return {}
    def send_event(s,*a):pass
g=gcode.GCodeDispatch(P());g.is_printer_ready=True;got=[]
for l in ['SCREEN_ROTATE_TEST DIR=1','SET_GCODE_OFFSET Z=-0.050 MOVE=1','SAVE_GCODE_STATE NAME=_e3v3se_ui','RESTORE_GCODE_STATE NAME=_e3v3se_ui','SDCARD_PRINT_FILE FILENAME="parts/my gear 2h.gcode"','TURN_OFF_HEATERS','CANCEL_PRINT']:
    n=l.split()[0]
    g.gcode_handlers=g.ready_gcode_handlers
    g.register_command(n,lambda c:got.append((c.get_command(),c.get_command_parameters())))
    g.gcode_handlers=g.ready_gcode_handlers
    g._process_commands([l],need_ack=False)
assert len(got)==7,got
print('commands OK')
