"""Load the module through Klipper's own config reader."""
import os,sys,configparser
K=os.environ['KLIPPER']+'/klippy';sys.path.insert(0,K)
import configfile
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'test_screens.py')).read();head=src[:src.index("import extras.e3v3se_ui as U")]
__file__=os.path.join(os.path.dirname(os.path.abspath(__file__)),'test_screens.py')
exec(head.replace("ED.E3V3SEMenuKeys=lambda *a:None","ED.E3V3SEMenuKeys=lambda *a:None"))
import extras.e3v3se_ui as U
def load(text):
    ob.pop('e3v3se_display',None);cp=configparser.RawConfigParser(strict=False,inline_comment_prefixes=(';','#'));cp.read_string(text);tr={}
    P2=Pr();P2.config_error=configparser.Error
    c=configfile.ConfigWrapper(P2,cp,tr,'e3v3se_ui');ui=U.load_config(c)
    unread=[k for k in cp.options('e3v3se_ui') if ('e3v3se_ui',k) not in tr];return ui,unread
Z='[stepper_z]\nposition_min: -3\nposition_max: 250\n'
ui,un=load('[e3v3se_ui]\n'+Z);assert not un
assert ui.movie_options[1:]==['220','220','240','164']
ui,un=load('[e3v3se_ui]\n[stepper_x]\nposition_max: 230\n[stepper_y]\nposition_max: 232.5\n'+Z);assert ui.movie_options[1:]==['230','232','240','164'],ui.movie_options
ui,un=load('[e3v3se_ui]\nlayout: sideways\n'+Z);assert not un and type(ui).__name__=='WideUI' and ui.movie_options[-2:]==['164','164'] and ui.lcd.screen_width==320
ui,un=load('[e3v3se_ui]\nlanguage: english\nlogging: False\naccent: green\ndim_after: 600\nfast_drawing: False\nanimations: False\nscreensaver: False\nspool_color: False\nbed_size: 230, 230\nmodel_zoom: 1.5\npreheat_petg: 235, 75\nload_length: 80\nunload_length: 70\nmoonraker_url: http://127.0.0.1:7125\n'+Z);assert not un,un
assert ui.beeper is None
try: load('[e3v3se_ui]\naccent: pink\n'+Z);raise SystemExit('accepted a wrong value')
except configparser.Error:print('config OK')
