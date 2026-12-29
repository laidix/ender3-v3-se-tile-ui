# Tile-style UI for the stock Ender-3 V3 SE display.
# Needs the matching display firmware (ender3-se-ui-display.tft).
#
# This file may be distributed under the terms of the GNU GPLv3 license.
import base64, bisect, collections, datetime, json, logging, os, random, re
import socket, struct, subprocess, sys, tempfile, textwrap, threading, time
import urllib.request, zlib
from . import e3v3se_display
from .TJC3224 import TJC3224_LCD

IMAGES = {
    "b_info": (12, 13), "b_macros": (17, 94), "b_move": (15, 79),
    "b_pause": (15, 93), "b_preheat": (15, 13), "b_print": (6, 13),
    "b_resume": (6, 94), "b_settings": (17, 93), "b_stop": (6, 12),
    "b_tune": (9, 13), "c_info": (12, 7), "c_macros": (17, 79),
    "c_move": (6, 7), "c_pause": (15, 78), "c_preheat": (17, 78),
    "c_print": (12, 12), "c_resume": (6, 93), "c_settings": (15, 7),
    "c_stop": (6, 6), "c_tune": (9, 7), "d_0": (0, 9), "d_1": (27, 113),
    "d_10": (0, 51), "d_11": (0, 52), "d_12": (27, 109), "d_13": (0, 74),
    "d_2": (0, 73), "d_3": (0, 34), "d_4": (27, 112), "d_5": (0, 71),
    "d_6": (0, 45), "d_7": (27, 114), "d_8": (0, 10), "d_9": (0, 28),
    "g_elapsed": (17, 6), "g_ends": (15, 94), "g_remaining": (12, 93),
    "i_back": (0, 44), "i_bed": (0, 97), "i_cool": (0, 13), "i_e": (0, 35),
    "i_fan": (0, 26), "i_flow": (0, 33), "i_folder": (0, 31),
    "i_graph": (0, 65), "i_home": (27, 111), "i_info": (0, 39),
    "i_load": (0, 70), "i_macro": (0, 95), "i_mesh": (0, 64),
    "i_more": (0, 43), "i_motor": (0, 106), "i_move": (0, 82),
    "i_nozzle": (0, 30), "i_ok": (0, 49), "i_preheat": (0, 50),
    "i_print": (0, 96), "i_save": (0, 66), "i_settings": (0, 58),
    "i_skip": (0, 56), "i_speed": (0, 27), "i_spool": (0, 55),
    "i_stats": (0, 63), "i_stop": (0, 42), "i_tune": (0, 57),
    "i_unload": (0, 69), "i_x": (27, 105), "i_y": (27, 118), "i_z": (27, 117),
    "i_zaxis": (0, 41), "l_axis": (9, 135), "l_back": (6, 120),
    "l_bed": (15, 42), "l_cancel": (6, 136), "l_continue": (15, 55),
    "l_cool": (15, 132), "l_done": (6, 133), "l_fan": (17, 45),
    "l_filament": (15, 66), "l_flow": (17, 37), "l_graph": (15, 16),
    "l_heat": (15, 46), "l_home": (9, 55), "l_info": (15, 44),
    "l_keep": (6, 38), "l_later": (15, 34), "l_level": (15, 134),
    "l_load": (15, 38), "l_macros": (15, 31), "l_me": (12, 148),
    "l_mesh": (15, 137), "l_more": (12, 137), "l_motor": (9, 102),
    "l_mx": (12, 133), "l_my": (15, 32), "l_mz": (17, 149),
    "l_nozzle": (12, 134), "l_ok": (12, 132), "l_petg": (15, 102),
    "l_pla": (6, 137), "l_purge": (15, 56), "l_restart": (15, 107),
    "l_savenow": (9, 24), "l_savez": (9, 31), "l_sensors": (9, 132),
    "l_skip": (6, 148), "l_speed": (9, 133), "l_spool": (9, 45),
    "l_start": (17, 55), "l_stats": (15, 115), "l_stop": (17, 110),
    "l_system": (17, 46), "l_tpu": (12, 31), "l_unload": (12, 23),
    "l_zoff": (9, 149), "m_axis": (9, 148), "m_back": (6, 118),
    "m_bed": (6, 119), "m_cancel": (9, 38), "m_continue": (15, 117),
    "m_cool": (6, 135), "m_done": (15, 135), "m_fan": (15, 118),
    "m_filament": (9, 137), "m_flow": (15, 45), "m_graph": (9, 36),
    "m_heat": (17, 31), "m_home": (9, 34), "m_info": (15, 43),
    "m_keep": (9, 37), "m_later": (15, 136), "m_level": (15, 113),
    "m_load": (6, 42), "m_macros": (15, 19), "m_me": (6, 45),
    "m_mesh": (9, 35), "m_more": (9, 136), "m_motor": (6, 102),
    "m_mx": (15, 119), "m_my": (17, 43), "m_mz": (17, 44),
    "m_nozzle": (17, 99), "m_ok": (15, 148), "m_petg": (6, 34),
    "m_pla": (15, 114), "m_purge": (6, 117), "m_restart": (9, 19),
    "m_savenow": (6, 24), "m_savez": (6, 35), "m_sensors": (15, 120),
    "m_skip": (6, 32), "m_speed": (15, 149), "m_spool": (15, 133),
    "m_start": (17, 109), "m_stats": (9, 32), "m_stop": (15, 23),
    "m_system": (6, 31), "m_tpu": (6, 132), "m_unload": (6, 55),
    "m_zoff": (17, 42), "name_control": (17, 152), "name_filament": (6, 84),
    "name_info": (15, 141), "name_preheat": (15, 152),
    "name_print": (12, 158), "name_settings": (6, 141),
    "pick_control": (17, 158), "pick_filament": (15, 158),
    "pick_info": (12, 71), "pick_preheat": (17, 71), "pick_print": (6, 158),
    "pick_settings": (12, 141), "q_32_0": (17, 70), "q_32_16": (6, 67),
    "q_32_24": (15, 70), "q_32_8": (12, 68), "q_64_0": (9, 76),
    "q_64_0_8": (9, 68), "q_64_16": (6, 76), "q_64_16_8": (9, 67),
    "q_64_24": (12, 77), "q_64_24_8": (17, 77), "q_64_32": (12, 76),
    "q_64_32_8": (17, 83), "q_64_40": (6, 83), "q_64_40_8": (12, 70),
    "q_64_48": (9, 77), "q_64_48_8": (12, 83), "q_64_56": (9, 83),
    "q_64_56_8": (17, 76), "q_64_8": (12, 67), "q_64_8_8": (15, 83),
    "r_again": (9, 69), "r_bed": (15, 76), "r_home1": (15, 69),
    "r_home2": (15, 140), "r_mesh": (9, 140), "r_paused": (6, 69),
    "r_print": (6, 140), "s_back": (0, 40), "s_bed": (27, 107),
    "s_cool": (0, 103), "s_e": (0, 46), "s_fan": (0, 47), "s_flow": (0, 29),
    "s_folder": (0, 14), "s_graph": (0, 59), "s_home": (0, 32),
    "s_info": (0, 101), "s_load": (0, 68), "s_macro": (0, 102),
    "s_mesh": (0, 61), "s_more": (0, 38), "s_motor": (0, 105),
    "s_move": (0, 100), "s_nozzle": (27, 110), "s_ok": (0, 48),
    "s_preheat": (0, 108), "s_print": (0, 107), "s_save": (0, 62),
    "s_settings": (0, 12), "s_skip": (0, 54), "s_speed": (0, 11),
    "s_spool": (0, 53), "s_stats": (0, 60), "s_stop": (0, 37),
    "s_tune": (0, 104), "s_unload": (0, 67), "s_x": (0, 72), "s_y": (27, 115),
    "s_z": (27, 116), "s_zaxis": (0, 36), "t_control": (12, 154),
    "t_done": (6, 1), "t_filament": (6, 17), "t_files": (17, 49),
    "t_graph": (6, 89), "t_heat": (9, 61), "t_info": (17, 61),
    "t_macros": (15, 106), "t_main": (12, 33), "t_mesh": (9, 80),
    "t_message": (12, 49), "t_move": (17, 1), "t_paused": (15, 89),
    "t_preheat": (12, 80), "t_printing": (17, 39), "t_probe": (6, 106),
    "t_restart": (15, 80), "t_save": (12, 1), "t_sensors": (12, 155),
    "t_settings": (6, 40), "t_skip": (9, 49), "t_spool": (9, 20),
    "t_start": (6, 85), "t_stats": (17, 20), "t_stop": (15, 138),
    "t_system": (9, 154), "t_tune": (6, 27), "t_wait": (6, 26),
    "tile_control": (6, 71), "tile_filament": (17, 141),
    "tile_info": (9, 141), "tile_preheat": (9, 71), "tile_print": (9, 158),
    "tile_settings": (15, 71)}

# Main screen: name, x and y of each tile
TILES = {
    "sideways": (
        ("print", 6, 34),
        ("preheat", 126, 34),
        ("filament", 191, 34),
        ("control", 256, 34),
        ("settings", 126, 96),
        ("info", 256, 96),
    ),
    "upright": (
        ("print", 6, 36),
        ("preheat", 162, 36),
        ("filament", 162, 97),
        ("control", 6, 158),
        ("settings", 84, 158),
        ("info", 162, 158),
    ),
}

# Fonts of the display file: number, height, width of each letter from the space on
FONTS = {
    "small": (2, 18, bytes((
        3, 4, 7, 8, 8, 13, 9, 4, 5, 5, 8, 8, 3, 8, 3, 5, 8, 8, 8, 8, 8, 8, 8,
        8, 8, 8, 3, 3, 8, 8, 8, 7, 13, 9, 9, 10, 9, 8, 8, 10, 10, 4, 8, 9, 7,
        12, 10, 10, 8, 10, 8, 8, 9, 10, 9, 13, 9, 9, 8, 5, 5, 5, 6, 6, 6, 7,
        8, 8, 8, 8, 5, 8, 8, 3, 3, 7, 3, 12, 8, 8, 8, 8, 5, 7, 5, 8, 8, 11, 7,
        8, 7, 5, 5, 5, 8))),
    "text": (3, 22, bytes((
        4, 5, 8, 10, 10, 16, 11, 5, 6, 6, 10, 10, 4, 10, 4, 6, 10, 10, 10, 10,
        10, 10, 10, 10, 10, 10, 4, 4, 10, 10, 10, 9, 16, 12, 11, 12, 12, 10,
        9, 12, 12, 4, 9, 11, 9, 15, 12, 12, 10, 12, 10, 10, 11, 12, 12, 16,
        12, 11, 10, 6, 6, 6, 8, 8, 7, 9, 10, 9, 10, 9, 6, 10, 10, 4, 4, 9, 4,
        14, 10, 10, 10, 10, 6, 9, 6, 10, 9, 13, 9, 9, 9, 6, 6, 6, 10))),
    "large": (4, 36, bytes((
        7, 9, 15, 18, 18, 27, 18, 9, 11, 11, 17, 17, 7, 17, 7, 10, 17, 17, 17,
        17, 17, 17, 17, 17, 17, 17, 7, 7, 17, 17, 17, 15, 27, 20, 18, 20, 19,
        16, 16, 20, 20, 8, 16, 19, 15, 25, 21, 21, 17, 21, 18, 18, 18, 20, 20,
        28, 20, 20, 18, 11, 10, 11, 13, 13, 12, 16, 17, 16, 17, 16, 11, 17,
        17, 7, 7, 16, 7, 25, 17, 17, 17, 17, 11, 15, 10, 17, 16, 23, 16, 16,
        15, 11, 10, 11, 17))),
    "huge": (5, 48, bytes((
        1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 36, 36, 36, 36, 36,
        36, 36, 36, 36, 36, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1,
        1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1,
        1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1,
        1, 1, 1, 1, 1, 1))),
    "title": (6, 26, bytes((
        5, 6, 10, 12, 12, 19, 13, 6, 7, 7, 12, 12, 5, 12, 5, 7, 12, 12, 12,
        12, 12, 12, 12, 12, 12, 12, 5, 5, 12, 12, 12, 11, 19, 14, 13, 14, 14,
        12, 11, 14, 14, 5, 11, 14, 11, 18, 14, 15, 12, 15, 12, 12, 13, 14, 14,
        20, 14, 14, 13, 7, 7, 7, 9, 9, 9, 11, 12, 11, 12, 11, 8, 12, 12, 5, 5,
        11, 5, 17, 12, 12, 12, 12, 8, 11, 7, 12, 11, 16, 11, 11, 11, 7, 7, 7,
        12))),
}

# Large clock digits: width and rectangles (x0, y0, x1, y1), one byte each
BIG_DIGITS = {
    "0": (46,
        "1303190310041d040d051f050c0620060b0722070a08230809092309080a240a"
        "080b130b1a0b250b070c110c1c0c250c070d100d1d0d260d060e0f0e1e0e260e"
        "060f0e0f1e0f270f05100e111f1027111f12281205120d1304140d1520132816"
        "2017291704160c1e031f0c212118292804220c2a2029292a042b0d2b202b282d"
        "052c0d2e052f0e2f1f2e282f1f30273006300e3106320f321e31273207331033"
        "1d332633073411341c342634083512351a352535093624370a3823380b392239"
        "0c3a213a0e3b1f3b103c1d3c143d193d"),
    "1": (46,
        "16041e0415051e0514061e0612071e0711081e0810091e090f0a1e0a0d0b1e0b"
        "0c0c1e0c0b0d1e0d090e140e080f130f07101210160e1e100611111107120f12"
        "08130e1309140d1409150b150a160a1615111e3c"),
    "2": (46,
        "130319030e041d040c0520050a062106080723070708240805092409040a250a"
        "050b120b190b260b050c0f0c1c0c260c060d0d0d1d0d260d070e0b0e080f090f"
        "1e0e270f1f1027161e1727171e1826191d1a261a1d1b251b1c1c251c1b1d241d"
        "1a1e231f19202220182121211722202216231f2315241f2414251e2513261d26"
        "12271c2711281b2810291a290f2a192a0e2b182b0d2c162c0c2d152d0b2e142e"
        "0a2f132f09301230083111310732103206330f3305340e340435293c"),
    "3": (46,
        "120319030d041d040a05200508062206060723070408240804092509050a250a"
        "050b0f0b1a0b260b060c0c0c1c0c260c070d0a0d1d0d270d070e090e1e0e270f"
        "1f1027141e1526161d1726171c1825181b192419191a231a141b221b0c1c211c"
        "0c1d1f1d0c1e1c1e0c1f1e1f0c2021200c2123210c222422172325231b242624"
        "1d2527251e2628261f2728282029292f1f3028311e322832033305331d332733"
        "033407341c34273403350b351935263503362636033725370338243803392239"
        "033a213a063b1f3b093c1c3c0e3d173d"),
    "4": (46,
        "1b0424051a0624061907240818092409170a240b160c240c150d240d140e240e"
        "140f1a0f13101a101211191211131813101417150f1616160e1715180d191419"
        "0c1a131b0b1c121c0a1d111d091e101f08200f2007210e2206230d2305240c25"
        "04260b2603270a281c0f242802292b301c31243c"),
    "5": (46,
        "08042509070a250b070c0f1107120e1606170e1911191b19061a1e1a061b211b"
        "061c221c061d231d061e241e061f251f0720262009210b21192127211c222722"
        "1d2327231e2428241f252826202728272028292b202c282e1f2f28301e312732"
        "053306331d332733053409341b34263405350d35183525350536253605372437"
        "0538233805392239053a203a063b1e3b093c1c3c0f3d173d"),
    "6": (46,
        "1b0323031504250413052505110625060f0725070e0825080c0925090b0a250a"
        "0b0b180b0a0c150c090d130d080e120e080f110f0710101007110f1206130e14"
        "06150d1505160d1705180c1916191e19131a211a111b221b101c241c0f1d251d"
        "041a0c1e0e1e261e041f271f042014201b202720042111211d21282104221022"
        "04230f231f22282304240e242024292404250d2604270c2c052d0d2f2125292f"
        "05300e3006310e312030293106320f32073310331f322833073411341d342734"
        "083513351b35273509362636093725370a3825380b3923390d3a223a0e3b213b"
        "113c1e3c153d1a3d"),
    "7": (46,
        "0304290b200c280d1f0e280e1f0f27101e1126121d1325141c1524161b172417"
        "1b1823181a1923191a1a221a191b221b191c211d181e201f1720202017211f21"
        "16221f2216231e2315241e2415251d2514261d2614271c2713281c29132a1b2a"
        "122b1b2b122c1a2c112d1a2d112e192e102f19300f3118320e3317340e351635"
        "0d3616360d3715370c3815390b3a143b0a3c133c"),
    "8": (46,
        "130319030f041e040c0520050b062206090723070808240808092509070a140a"
        "190a260a060b110b1c0b260b060c0f0c1d0c270c060d0e0d1e0d270d050e0e0e"
        "1f0e271020112711050f0d131f12271406140e151e15271506160f161e162616"
        "071710171d172617071811181c182518081913191a192419091a151a181a231a"
        "0a1b221b0b1c211c0c1d1f1d0e1e1d1e0e1f1e1f0c2020200b2121210a222322"
        "08231423172324230724122419242524062510251b25262506260f261d262726"
        "05270e271e27272705280d281f2828282029282904290c2b042c0b2c032d0b2f"
        "212a293104300c322032293204330d332033283305340e341e34283405351035"
        "1d352735063613361a3627360637263707382538083924390a3a233a0b3b213b"
        "0e3c1e3c133d1a3d"),
    "9": (46,
        "130318030f041c040c051e050b062006090721070808220807092309070a240a"
        "060b120b1a0b250b050c100c1c0c260c1d0d260d050d0e0e040f0d0f1e0e270f"
        "1f10271004100c1203130c142011281403150b1703180c1921152919041a0c1b"
        "201a291b1f1c291c041c0d1d1e1d291d051e0e1e1d1e291e051f101f1c1f291f"
        "06201220192029200621292107221f2208231e2309241d240a251c2521222925"
        "0c261a260f271727212628272028282a202b272b1f2c272d1e2e262f1d302530"
        "1c3125311b3224321a3324331834233415352235073621360737203707381f38"
        "07391e39073a1c3a073b1a3b073c173c0a3d123d"),
    ":": (22,
        "09110c1107120e1206130f140515101806190f1a071b0e1b081c0c1c08320d32"
        "07330e3306340f3505361039063a0f3b073c0e3c093d0c3d"),
}

PERCENT_LIB, PERCENT_BASE = 27, 145


def rgb(r, g, b):
    return (r >> 3) << 11 | (g >> 2) << 5 | b >> 3


BLACK, WHITE = 0x0000, 0xFFFF
ORANGE = rgb(255, 110, 16)
GREY = rgb(150, 150, 150)
PANEL = rgb(34, 34, 34)
LINE = rgb(60, 60, 60)
EMPTY = rgb(40, 40, 40)

ACCENTS = {"orange": (255, 110, 16), "green": (112, 196, 48)}
BLUE = rgb(70, 160, 255)

ROW_Y = 34
ROW_H = 32
CHAR_W = 8
TEXT_FONT = 0x01


def ascii_text(text):
    return str(text).encode("ascii", "replace").decode()


def text_width(text, font):
    widths = FONTS[font][2]
    return sum(widths[ord(c) - 32] for c in ui_text(text))


def ui_text(text):
    """The degree sign has the place of ` in the fonts of the display file."""
    return ascii_text(str(text).replace("`", "'").replace("\u00b0", "`"))


def hhmm(seconds):
    minutes = int(seconds) // 60
    if minutes < 60:
        return "%dm" % minutes
    return "%dh %02dm" % (minutes // 60, minutes % 60)


THUMB = 114
LOADING_WAIT = .8
REPLAY_TIME = 3.5
SETTLE_TIME = 1.5
GROW_TIME, DRAIN_TIME = .7, 1.2
PAGES = 4  # model, hundred tiles, graph, details
CONTROLS_TIMEOUT = 15.
INFO_TIME = 2.

# Layout of the print screens: the model fills the top, then a bar and a block.
STAGES = ("view", "start", "begin", "done", "again", "pick", "skip")
ROW_Y1, TILE_Y = 236, 254
TITLE_H = 49



def shades(base, low):
    result = []
    for n in range(7):
        k = low + (1. - low) * n / 6
        result.append(rgb(*[int(c * k) for c in base]))
    return result


BED_VALUE, BED_COLOR, GRID_COLOR = 29, rgb(44, 48, 54), rgb(92, 98, 106)


def model_palette(base):
    """Colors for: empty, to be printed, printed, current layer, skipped, bed."""
    light = tuple(c + (255 - c) * 6 // 10 for c in base)
    return ([0] + shades((112, 120, 132), .35) + shades(base, .35)
            + shades(light, .45) + shades((130, 40, 44), .35)
            + [BED_COLOR, rgb(92, 98, 106), rgb(150, 156, 164), BLACK])


def readable(color):
    """Lift dark filament colors so that they show up on black."""
    peak = max(color)
    if peak < 40:
        return (150, 150, 158)
    if peak < 170:
        return tuple(c * 170 // peak for c in color)
    return color


MESH_COLORS = [0] + [rgb(*c) for c in (
    (40, 70, 220), (30, 130, 235), (30, 190, 220), (40, 200, 140), (90, 205, 70),
    (185, 210, 50), (245, 190, 40), (250, 125, 30), (235, 50, 40))] + [
        rgb(58, 62, 70)]


def render_mesh(matrix, width, height):
    """Bed mesh as an isometric height map, scaled up in Z."""
    ny, nx = len(matrix), len(matrix[0])
    low = min(min(row) for row in matrix)
    span = max(max(max(row) for row in matrix) - low, .02)
    lift = min(26., max(8., span * 60.))
    pixels = bytearray(width * height)
    half = 101.

    def height_at(x, y):
        gx, gy = x * (nx - 1), y * (ny - 1)
        ix, iy = min(int(gx), max(0, nx - 2)), min(int(gy), max(0, ny - 2))
        fx, fy = gx - ix, gy - iy
        jx, jy = min(ix + 1, nx - 1), min(iy + 1, ny - 1)
        a = matrix[iy][ix] * (1 - fx) + matrix[iy][jx] * fx
        b = matrix[jy][ix] * (1 - fx) + matrix[jy][jx] * fx
        return ((a * (1 - fy) + b * fy) - low) / span
    for sx in range(3, width - 3):
        side = (sx - width / 2.) / half
        reach = 1. - abs(side)
        if reach <= 0:
            continue
        steps = max(1, int(reach * 110))
        last = 0
        for n in range(steps + 1):
            depth = -reach + 2. * reach * n / steps
            x, y = (1 + side + depth) / 2, (1 + side - depth) / 2
            level = height_at(min(1., max(0., x)), min(1., max(0., y)))
            sy = int(78 + depth * 52 - level * lift)
            value = 1 + min(8, int(level * 9))
            for row in range(max(0, sy), min(height, sy + 3)):
                pixels[row * width + sx] = value
            last = sy + 3
        for row in range(last, min(height, int(78 + reach * 52) + 8)):
            pixels[row * width + sx] = 10
    return bytes(pixels)




class Movie:
    """Layer frames made by e3v3se_layers.py."""

    def __init__(self, path):
        with open(path, "rb") as f:
            size = struct.unpack(">I", f.read(4))[0]
            head = json.loads(f.read(size).decode())
            self.blob = f.read()
        self.names, self.clock = head.get("names", []), head.get("clock", [])
        self.grid = head.get("grid")
        self.zoomed = bool(self.grid)
        offset, size = head.get("owners", (0, 0))
        self.owners = (zlib.decompress(self.blob[offset:offset + size])
                       if size else b"")
        self.width, self.height = head["width"], head["height"]
        self.layers, self.frames = head["layers"], head["frames"]
        self.firsts = [frame[0] for frame in self.frames]

    def find(self, position=None, layer=None):
        if layer is None:
            layer = bisect.bisect_right(self.layers, position) - 1
        return layer, bisect.bisect_right(self.firsts, layer) - 1

    def image(self, frame):
        first, offset, size = self.frames[frame]
        return zlib.decompress(self.blob[offset:offset + size])

    def blank(self):
        """Canvas before the first frame, see _draw_ground()."""
        return bytes([BED_VALUE if self.zoomed else 0]) * (self.width * self.height)

    def changes(self, old, new, colors, top, bottom):
        rows, width = [], self.width
        for start in range(top * width, bottom * width, width):
            a, b = old[start:start + width], new[start:start + width]
            rows.append([] if a == b else [
                colors[q] if q != p and q else None for p, q in zip(a, b)])
        return find_rects(rows, top)


def time_part(clock, position):
    """Part of the printing time that has passed at a file position."""
    n = bisect.bisect_right(clock, [position, 2.])
    if n == 0 or n == len(clock):
        return clock[-1][1] if n else 0.
    (at, part), (later, more) = clock[n - 1], clock[n]
    return part + (more - part) * (position - at) / max(1, later - at)


def sweep(items, upwards=False, band=8):
    """Order that moves one straight edge over the picture.

    Rectangles are cut into bands, so that nothing appears ahead of the edge.
    """
    parts = []
    for color, (x0, y0, x1, y1) in items:
        while y0 <= y1:
            row = y0 // band
            end = min(y1, row * band + band - 1)
            parts.append((-row if upwards else row, color, (x0, y0, x1, end)))
            y0 = end + 1
    return [part[1:] for part in sorted(parts)]


def loading_cube(height):
    """Rows of palette numbers: a cube that is filled up to a height."""
    half, tall = 36, 44
    rows = []
    for y in range(-tall - half // 2, half // 2 + 1):
        row = []
        for x in range(-half, half + 1):
            edge = (half - abs(x)) // 2
            value = None
            for level, first in ((height, 8), (tall, 1)):
                if level and abs(y + level) <= edge:
                    value = first + 6
                elif level and -level < y <= edge:
                    value = first + (5 if x < 0 else 3)
                if value is not None:
                    break
            row.append(value)
        rows.append(row)
    return rows


def by_color(items, size=240):
    """Same colors next to each other, so that they share a message.

    Only for rectangles that do not overlap. Small groups keep the picture
    growing from top to bottom.
    """
    items = list(items)
    return [item for n in range(0, len(items), size)
            for item in sorted(items[n:n + size], key=lambda item: item[0])]


def make_movie(source, options, started=lambda path: None):
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          "e3v3se_layers.py")
    handle, out = tempfile.mkstemp(".layers")
    os.close(handle)
    started(out)
    try:
        job = subprocess.run([sys.executable, script, source, out] + options,
                             timeout=900,
                             stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        if job.returncode:
            raise ValueError(job.stderr.decode("utf-8", "ignore")[-300:])
        return Movie(out)
    finally:
        os.unlink(out)


def read_png(data):
    """Decode an 8-bit RGB(A) PNG into (width, height, channels, rows)."""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    pos, packed, head = 8, b"", None
    while pos + 8 <= len(data):
        size, kind = struct.unpack(">I4s", data[pos:pos + 8])
        chunk = data[pos + 8:pos + 8 + size]
        if kind == b"IHDR":
            head = struct.unpack(">IIBBBBB", chunk)
        elif kind == b"IDAT":
            packed += chunk
        pos += size + 12
    if head is None or head[2] != 8 or head[3] not in (2, 6) or head[6]:
        return None
    width, height = head[0], head[1]
    if width * height > 1024 * 1024:
        return None
    bpp = 3 if head[3] == 2 else 4
    raw = zlib.decompress(packed)
    stride, rows, last = width * bpp, [], bytearray(width * bpp)
    for y in range(height):
        start = y * (stride + 1)
        mode, line = raw[start], bytearray(raw[start + 1:start + 1 + stride])
        if mode == 1:
            for i in range(bpp, stride):
                line[i] = (line[i] + line[i - bpp]) & 255
        elif mode == 2:
            for i in range(stride):
                line[i] = (line[i] + last[i]) & 255
        elif mode == 3:
            for i in range(stride):
                left = line[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + (left + last[i]) // 2) & 255
        elif mode == 4:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                c = last[i - bpp] if i >= bpp else 0
                b = last[i]
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                best = a if pa <= pb and pa <= pc else b if pb <= pc else c
                line[i] = (line[i] + best) & 255
        rows.append(line)
        last = line
    return width, height, bpp, rows


def load_thumbnail(path):
    """PNG preview of a G-code file cropped and scaled."""
    with open(path, "rb") as f:
        text = f.read(1024 * 1024).decode("latin-1")
    found = []
    for match in re.finditer(r"; thumbnail begin (\d+)[x ](\d+)[^\n]*\n(.*?)"
                             r"; thumbnail end", text, re.S):
        found.append((min(int(match.group(1)), int(match.group(2))),
                      match.group(3)))
    found.sort(key=lambda t: t[0])
    big = [t for t in found if t[0] >= THUMB]
    if not found:
        return None
    body = (big[0] if big else found[-1])[1]
    image = read_png(base64.b64decode(re.sub(r"[;\s]", "", body)))
    if image is None:
        return None
    width, height, bpp, rows = image

    def solid(row, x):
        return bpp == 3 or row[x * 4 + 3] > 100
    ys = [y for y in range(height) if any(solid(rows[y], x) for x in range(width))]
    xs = [x for x in range(width) if any(solid(row, x) for row in rows)]
    if not xs or not ys:
        return None
    x0, x1, y0, y1 = xs[0], xs[-1] + 1, ys[0], ys[-1] + 1
    box = (x0, x1, y0, y1)
    return scale_image(rows, bpp, box, THUMB)


def scale_image(rows, bpp, box, size):
    x0, x1, y0, y1 = box
    scale = max(x1 - x0, y1 - y0) / float(size)
    out_w = max(1, int((x1 - x0) / scale))
    out_h = max(1, int((y1 - y0) / scale))
    out = []
    for y in range(out_h):
        top = y0 + int(y * scale)
        bottom = min(y1, max(top + 1, y0 + int((y + 1) * scale)))
        line = []
        for x in range(out_w):
            left = x0 + int(x * scale)
            right = min(x1, max(left + 1, x0 + int((x + 1) * scale)))
            total, count, area = [0, 0, 0], 0, 0
            for row in rows[top:bottom]:
                for i in range(left * bpp, right * bpp, bpp):
                    area += 1
                    if bpp == 3 or row[i + 3] > 100:
                        count += 1
                        total[0] += row[i]
                        total[1] += row[i + 1]
                        total[2] += row[i + 2]
            line.append(tuple(t // count for t in total)
                        if count * 2 >= area else None)
        out.append(line)
    return Thumbnail(out_w, out_h, out)


class Thumbnail:
    LEVELS = 7

    def __init__(self, width, height, pixels):
        self.width, self.height, self.pixels = width, height, pixels
        light = sorted(sum(p) for row in pixels for p in row if p)
        low, high = light[len(light) // 50], light[-1 - len(light) // 50]
        span = max(1, high - low)
        self.shade = [[None if p is None else max(0, min(
            self.LEVELS - 1, (sum(p) - low) * self.LEVELS // span))
            for p in row] for row in pixels]

    def _tint(self, level, base):
        k = 0.35 + 0.65 * level / (self.LEVELS - 1)
        return rgb(*[int(c * k) for c in base])

    def progress(self, top, bottom, line, base):
        """Rectangles for some rows; rows from `line` down are printed."""
        grey = [self._tint(n, (190, 196, 204)) for n in range(self.LEVELS)]
        done = [self._tint(n, base) for n in range(self.LEVELS)]
        return find_rects([[None if v is None else (done if y >= line else grey)[v]
                             for v in self.shade[y]]
                            for y in range(top, bottom)], top)

    def preview(self):
        peak = sorted(max(p) for row in self.pixels for p in row if p)
        gain = max(1., 235. / max(1, peak[len(peak) * 9 // 10]))

        def color(p):
            return rgb(*[min(255, int(c * gain / 42.5 + .5) * 42) for c in p])
        return find_rects([[p and color(p) for p in row]
                            for row in self.pixels], 0)


def find_rects(rows, top):
    groups, active = {}, {}
    for n, row in enumerate(rows + [[]]):
        runs, x = {}, 0
        while x < len(row):
            start, value = x, row[x]
            while x < len(row) and row[x] == value:
                x += 1
            if value is not None:
                runs[(start, x - 1, value)] = active.get(
                    (start, x - 1, value), n)
        for key, first in active.items():
            if key not in runs:
                groups.setdefault(key[2], []).append(
                    (key[0], top + first, key[1], top + n - 1))
        active = runs
    return [(value, rect) for value, rects in groups.items()
            for rect in rects]


def without_time(name):
    """Slicers add the print time to the name, the screens show it anyway."""
    return re.sub(r"(?<=.)[_ ](?:\d+[dhms])+$", "", name)


def seconds(text):
    units = {"d": 86400, "h": 3600, "m": 60, "s": 1}
    return sum(int(n) * units[u] for n, u in re.findall(r"(\d+) *([dhms])", text))


def short_time(text):
    parts = text.split()
    return " ".join(parts[:2] if len(parts) > 2 else parts)


class PacedLCD(TJC3224_LCD):
    """Queues frames and sends them no faster than the display link allows."""

    def __init__(self, serial, reactor, on_idle):
        super().__init__(serial)
        self.data_frame = self.data_frame_head
        self.reactor = reactor
        self.on_idle = on_idle
        self.queue = collections.deque()
        self.timer = reactor.register_timer(self._pump)
        self.running = False
        self.dirty = False
        self.art = collections.deque()
        self.palette = None
        self.pace = 0.003
        self.plain = False
        self.fast = True
        self.idle_since = 0.

    def raw(self, code, *values):
        """A command the parent class does not know; 16 bit values."""
        self.queue.append(struct.pack(">BB", 0xAA, code)
                          + struct.pack(">%dH" % len(values), *values))
        self.kick()

    def _fast_frame(self):
        """The next rectangles of one color in the display's own fast command."""
        color = self.art[0][0]
        frame = struct.pack(">BBH", 0xAA, 0x09, color)
        for count in range(12):
            if not self.art or self.art[0][0] != color or self.art[0][1][2] > 255:
                break
            x0, y0, x1, y1 = self.art[0][1]
            longer = frame + bytes((x0, y0, x1 - x0 + 1, y1 - y0 + 1))
            if count and bytes(self.data_frame_tail) in longer:
                break
            frame = longer
            self.art.popleft()
        return frame

    def fast_fill(self, color, rects):
        """Rectangles of one color, for the changed display program only."""
        for n in range(0, len(rects), 12):
            frame = struct.pack(">BBH", 0xAA, 0x09, color)
            for x0, y0, x1, y1 in rects[n:n + 12]:
                frame += bytes((x0, y0, x1 - x0 + 1, y1 - y0 + 1))
            self.queue.append(frame)
        self.kick()

    def send(self):
        self.queue.append(bytes(self.data_frame))
        self.data_frame = self.data_frame_head
        self.kick()

    def _halve(self, frame):
        """Send a bar across the top in two parts.

        The display takes it for the title bar of the stock menu otherwise,
        and paints it in the color of that.
        """
        x0, y0, x1, y1 = struct.unpack(">4H", frame[2:10])
        if x0 > 1 or y0 > 1 or x1 <= 230 or y1 >= 40:
            return frame
        self.queue.appendleft(frame[:2] + struct.pack(">4H", 120, y0, x1, y1))
        return frame[:2] + struct.pack(">4H", x0, y0, 119, y1)

    def clear(self):
        self.queue.clear()
        self.art.clear()

    def redraw(self):
        self.dirty = True
        self.kick()

    def kick(self):
        if not self.running:
            self.running = True
            self.reactor.update_timer(self.timer, self.reactor.NOW)

    def _pump(self, eventtime):
        try:
            if not self.queue and self.dirty:
                self.dirty = False
                self.on_idle()
            floor = 0.004
            if self.queue:
                frame = self.queue.popleft()
            elif self.art and self.fast and not self.plain and (
                    self.art[0][1][2] < 256):
                frame = self._fast_frame()
                floor = self.pace
            elif self.art:
                color, rect = self.art[0]
                palette = struct.pack(">BBHH", 0xAA, self.cmd_set_palette,
                                      color, WHITE)
                if palette != self.palette:
                    frame = palette
                else:
                    self.art.popleft()
                    frame = struct.pack(">BB4H", 0xAA, self.cmd_fill_rectangle,
                                        *rect)
                floor = self.pace
            else:
                self.running = False
                self.idle_since = self.reactor.monotonic()
                return self.reactor.NEVER
            if frame[1] == self.cmd_set_palette:
                self.palette = frame
            elif frame[1] == self.cmd_fill_rectangle and not self.plain:
                frame = self._halve(frame)
            # One message, so that a full buffer never drops half a command
            frame += bytes(self.data_frame_tail)
            self.serial.write(frame)
            size = len(frame)
            return self.reactor.monotonic() + max(floor, size / 11000. + 0.0015)
        except Exception:
            logging.exception("e3v3se_ui: display write failed")
            self.clear()
            self.running = False
            return self.reactor.NEVER


def network_info():
    address = "no connection"
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        probe.connect(("10.255.255.255", 1))
        address = probe.getsockname()[0]
    except OSError:
        pass
    finally:
        probe.close()
    wifi = "not used"
    try:
        with open("/proc/net/wireless") as f:
            for line in f.readlines()[2:]:
                level = float(line.split()[3])
                word = ("strong" if level > -60 else
                        "good" if level > -70 else "weak")
                wifi = "%s (%d dBm)" % (word, level)
    except (OSError, IndexError, ValueError):
        pass
    return address, wifi


def part_name(name):
    name = re.sub(r"(?i)[_ ]*id[_:]*\d+", "", name)
    copy = re.search(r"(?i)[_ ]*copy[_ ]*(\d+)$", name)
    if copy:
        name = name[:copy.start()]
    name = re.sub(r"(?i)\.(stl|3mf|obj|step|stp)$", "", name).strip("_ ")
    name = name.replace("_", " ").capitalize()
    if copy and int(copy.group(1)):
        name += " #%d" % (int(copy.group(1)) + 1)
    return name or "Part"


def parse_color(text):
    match = re.match(r"#?([0-9a-fA-F]{6})", text or "")
    if not match:
        return None
    value = int(match.group(1), 16)
    return value >> 16, value >> 8 & 255, value & 255


class Value:
    """A setting that can be edited with the knob."""

    def __init__(self, get, apply, step, fast, low, high, fmt="%d", live=False):
        self.get, self.apply = get, apply
        self.step, self.fast = step, fast
        self.low, self.high = low, high
        self.fmt, self.live = fmt, live


class Row:
    def __init__(self, icon, label=None, text=None, action=None, value=None,
                 note=None, more=False, swatch=None):
        self.icon, self.label, self.text = icon, label, text
        self.action, self.value, self.note = action, value, note
        self.more, self.swatch = more, swatch


class Screen:
    def __init__(self, kind, title, icon, rows=(), lines=(), first_row=0):
        self.kind, self.title, self.icon = kind, title, icon
        self.rows, self.lines = list(rows), list(lines)
        self.first_row = first_row
        self.sel = self.top = 0
        self.edit = None
        self.path = None
        self.created = 0.
        self.tick = None
        self.scrub = None
        self.page = 0
        self.replay = None


class PauseGate:
    """Stands between the file reader and the G-code parser.

    Runs PAUSE right before the first line of a chosen layer. That line is
    not executed: the reader is told to read it again after the resume.
    """

    def __init__(self, card, on_pause):
        self.card, self.gcode = card, card.gcode
        self.on_pause = on_pause
        self.path, self.targets = None, {}
        card.gcode = self

    def __getattr__(self, name):
        return getattr(self.gcode, name)

    def run_script(self, script):
        if self.targets and self._due():
            return
        self.gcode.run_script(script)

    def _due(self):
        card = self.card
        try:
            if not card.cmd_from_sd or card.current_file is None:
                return False
            if card.current_file.name != self.path:
                return False
            passed = [n for n, at in self.targets.items() if at <= card.file_position]
            if not passed:
                return False
            layer = max(passed)
            late = card.file_position - self.targets[layer]
            for n in passed:
                del self.targets[n]
            if late > 4096:
                return False
        except Exception:
            logging.exception("e3v3se_ui: pause check failed")
            self.targets = {}
            return False
        try:
            self.gcode.run_script("PAUSE")
        except self.gcode.error as e:
            logging.warning("e3v3se_ui: could not pause: %s", e)
            return False
        card.next_file_position = card.file_position
        self.on_pause(layer)
        return True


def travel_size(config):
    """Bed size as far as the axes tell; the usual 220 mm if they do not."""
    result = []
    for name in ("stepper_x", "stepper_y"):
        try:
            size = int(config.getsection(name).getfloat(
                "position_max", 220., note_valid=False))
        except Exception:
            size = 220
        result.append(size if 100 <= size <= 500 else 220)
    return tuple(result)


def start_commands(path):
    """G-code lines before the first printed line."""
    lines = []
    with open(path, "rb") as f:
        for n, raw in enumerate(f):
            # Slicers mark the start G-code itself as ";TYPE:Custom"
            if (raw[:6] == b";TYPE:" and raw[6:12].lower() != b"custom"
                    or raw[:7] == b";LAYER:" or n > 20000):
                break
            line = raw.split(b";", 1)[0].strip()
            if line:
                lines.append(line.decode("utf-8", "ignore"))
                if len(lines) > 300:
                    break
    return lines


def heater_commands(lines, macros, given=None, depth=0):
    """M104, M109, M140 and M190 in the order in which they run.

    Yields the command and its temperature, None if only the template knows it.
    """
    given, names = given or {}, {}

    def value(text):
        """A number, a parameter with its default, or a name set before."""
        text = text.strip().strip("{}").strip()
        if re.search(r"[-+*/]", re.sub(r"\(.*?\)", "", text)):
            return None
        match = re.match(r"PARAMS\.(\w+)", text)
        if match and match.group(1) in given:
            text = given[match.group(1)]
        elif match:
            match = re.search(r"DEFAULT\(\s*[\"']?([\d.]+)", text)
            text = match.group(1) if match else ""
        elif re.match(r"[A-Z_]\w*", text):
            return names.get(re.match(r"\w+", text).group(0))
        match = re.match(r"\d+(?:\.\d+)?", text.strip("\"'"))
        return float(match.group(0)) if match else None
    for raw in lines:
        for name, text in re.findall(r"\{%-?\s*SET\s+(\w+)\s*=(.*?)-?%\}", raw.upper()):
            names[name] = value(text)
        for line in re.sub(r"\{%.*?%\}", "\n", raw).splitlines():
            line = line.split(";", 1)[0].strip().upper()
            name = (line.split() or [""])[0]
            if name in ("M104", "M109", "M140", "M190"):
                match = re.search(r"\bS\s*(\{.*?\}|[\d.]+)", line)
                if match:
                    yield name, value(match.group(1))
            elif name in macros and depth < 8:
                params = {}
                for key, text in re.findall(r"(\w+)=(\{.*?\}|\S+)", line):
                    number = value(text)
                    if number is not None:
                        params[key] = str(number)
                for found in heater_commands(macros[name].splitlines(), macros,
                                             params, depth + 1):
                    yield found


def plan_start(lines, macros):
    """What happens before a print: steps and final temperatures.

    macros: G-code of the printer's macros by upper case name.
    """
    text, settings, todo, seen = [], [], list(lines), set()
    while todo:
        raw = todo.pop(0)
        settings.append(raw.upper())
        # A command may stand between template tags on one line
        for line in re.sub(r"\{%.*?%\}", "\n", raw).splitlines():
            line = line.strip().upper()
            text.append(line)
            name = (line.split() or [""])[0]
            if name in macros and name not in seen:
                seen.add(name)
                todo.extend(macros[name].splitlines())
    whole = "\n".join(text)
    goals = {}
    kinds = (("bed", "BED", "M1[49]0", "M190"),
             ("nozzle", "EXTRUDER|HOTEND|NOZZLE|TOOL", "M10[49]", "M109"))
    ran = list(heater_commands(lines, macros))
    own = "\n".join(lines).upper()
    for key, names, codes, wait in kinds:
        found = re.findall(r"\b\w*(?:%s)\w*=([\d.]+)" % names, own)
        found += re.findall(r"^%s\b.*?\bS([\d.]+)" % codes, own, re.M)
        if not found:
            found = re.findall(r"PARAMS\.\w*(?:%s)\w*\s*\|\s*DEFAULT\(([\d.]+)"
                               % names, "\n".join(settings))
        found = [float(v) for v in found if v.count(".") < 2 and v.strip(".")]
        # The printer waits for the last M109 or M190, that is the real goal
        waits = [heat for code, heat in ran if code == wait and heat != 0.]
        if waits and waits[-1]:
            goals[key] = waits[-1]
        elif found and max(found) > 0:
            goals[key] = max(found)
    steps = []
    if re.search(r"^G28\b", whole, re.M):
        steps.append("homing")
    if "BED_MESH_CALIBRATE" in whole:
        steps.append("mesh")
    elif "BED_MESH_PROFILE" in whole:
        steps.append("load")
    return steps, goals


class PrintStart:
    """Progress of heating, homing and leveling before the first line."""

    USUAL = {"homing": 25., "mesh": 120., "load": 1., "bed": 2., "nozzle": .8,
             "rest": 12.}
    PATIENCE = 15.

    def __init__(self, now, steps, goals, temps, mesh, learned):
        self.begin, self.goals, self.mesh = now, dict(goals), mesh
        self.learned, self.seconds = bool(learned), dict(self.USUAL, **learned)
        self.first = dict(temps)
        self.steps = ["bed", "nozzle"] + steps
        self.done, self.active, self.part = {}, {}, {}
        self.skipped = set()
        self.taps = self.percent = 0
        self.points = 0
        self.left = None

    def _weight(self, step):
        if step in ("bed", "nozzle"):
            return self.seconds[step] * max(
                1., self.goals.get(step, 0.) - self.first[step])
        return self.seconds[step]

    def homing(self, now, finished):
        self.active.setdefault("homing", now)
        if finished:
            self.done.setdefault("homing", now)

    def tap(self):
        if "mesh" in self.active and "mesh" not in self.done:
            self.taps += 1

    def update(self, now, heaters, mesh, points):
        """heaters: {name: (temperature, target)}; mesh: the active mesh."""
        self.points = points
        for step, (value, target) in heaters.items():
            if target > self.goals.get(step, 0.):
                self.goals[step] = target
            goal = self.goals.get(step, 0.)
            if goal <= 0.:
                continue
            if target > 0:
                self.active.setdefault(step, now)
            span = max(1., goal - self.first[step])
            self.part[step] = max(self.part.get(step, 0.),
                                  min(1., (value - self.first[step]) / span))
            if target >= goal and value >= goal - 2:
                self.done.setdefault(step, now)
        for step in ("mesh", "load"):
            if step in self.steps and mesh is not self.mesh:
                self.active.setdefault(step, now)
                if mesh is not None:
                    self.done.setdefault(step, now)
        self._find_skipped(now)
        total = spent = 0.
        for step in self.steps:
            if step in self.skipped or (
                    step in ("bed", "nozzle") and not self.goals.get(step)):
                continue
            weight = self._weight(step)
            total += weight
            spent += weight * self.fraction(step, now)
        rest = self.seconds["rest"]
        if all(step in self.done or step in self.skipped for step in self.steps
               if step not in ("bed", "nozzle") or self.goals.get(step)) and self.done:
            spent += min(.9 * rest, now - max(self.done.values()))
        total += rest
        self.percent = max(self.percent, min(99, int(100 * spent / total)))
        self.left = total - spent

    def _find_skipped(self, now):
        """A macro may leave out homing or leveling when it is not needed."""
        waiting = [step for step in self.steps if step not in self.done and (
            step not in ("bed", "nozzle") or self.goals.get(step))]
        idle = [step for step in waiting if step not in self.active]
        if self.done and idle == waiting and (
                now - max(self.done.values()) > self.PATIENCE):
            self.skipped = set(idle)
        elif "homing" in idle and "mesh" in self.active:
            self.skipped = {"homing"}
        else:
            self.skipped &= set(idle)

    def fraction(self, step, now):
        if step in self.done:
            return 1.
        if step in ("bed", "nozzle"):
            return min(.99, self.part.get(step, 0.))
        if step not in self.active:
            return 0.
        if step == "mesh" and self.taps and self.points:
            return min(.97, self.taps / float(self.points))
        return min(.95, (now - self.active[step]) / max(1., self.seconds[step]))

    def lessons(self, now):
        """How long each step took, for the next print."""
        result, last = {}, self.begin
        for step, when in sorted(self.done.items(), key=lambda item: item[1]):
            took, last = when - last, when
            if step in ("bed", "nozzle"):
                span = self.goals[step] - self.first[step]
                if span > 15:
                    result[step] = max(.05, took / span)
            else:
                result[step] = max(1., took)
        if result:
            result["rest"] = max(2., now - last)
        return result


LESSONS = "~/.cache/e3v3se_ui.json"


class E3v3seUI(e3v3se_display.E3v3seDisplay):
    # Sizes that differ between the layouts
    W, H, COLS, ROWS = 240, 320, 28, 8
    TILE_X = (16, 88, 160)
    FOOTER_Y, PAGE_FOOTER_Y, FOOTER_X = 291, 198, (4, 90, 176)
    BAR_Y, BLOCK_Y, BED_Y = 226, 232, 88
    MODEL_X, BED_X, GRID_X = 120, 16, (0, 32)
    GRID_Y = 112
    CANVAS = ()
    VALUE_X = 136
    MESH_AT, MESH_AREA, MESH_SCALE_Y = (16, 53), (0, 53, 239, 196), 214
    PROBE_Y = (90, 130, 190)
    SAVER_Y = (100, 172, 184, 296)
    LAYOUT, NAME_AT, HUNDRED_AT = "upright", (10, 224, 262), (40, 36)

    def __init__(self, config):
        super().__init__(config)
        global ORANGE
        self.accent = ACCENTS[config.getchoice(
            "accent", {name: name for name in ACCENTS}, "orange")]
        ORANGE = rgb(*self.accent)
        self.spool_color = config.getboolean("spool_color", True)
        self.dim_after = config.getint("dim_after", 300, minval=0)
        self.screensaver = config.getboolean("screensaver", True)
        self.load_length = config.getfloat("load_length", 60., above=0.)
        self.unload_length = config.getfloat("unload_length", 60., above=0.)
        self.estimates = {}
        self.history = collections.deque(maxlen=112)
        self.ticks = 0
        self.save_z = None
        self.filament_heat = False
        self.gate = None
        self.paused_at = None
        self.marquee = 0
        self.presets = [
            (name, config.getintlist("preheat_" + name, default, count=2))
            for name, default in (("pla", (200, 60)), ("petg", (230, 80)),
                                  ("tpu", (220, 50)))]
        self.lcd = PacedLCD(self.serial_bridge, self.reactor, self._flush)
        self.lcd.screen_width, self.lcd.screen_height = self.W, self.H
        self.lcd.fast = config.getboolean("fast_drawing", True)
        self.animations = config.getboolean("animations", True)
        self.screen = Screen("home", "main", "home")
        self.last_input = 0.
        self.drawn = {}
        self.message = None
        self.progress = 0
        self.subdir = ""
        self.z_target = None
        self.z_busy = False
        self.homing = False
        self.started = False
        self.thumbs = collections.OrderedDict()
        self.thumb_jobs = set()
        self.movie = (None, None)
        self.wipe, self.drain = None, False
        self.clocks = collections.OrderedDict()
        self.movie_job = self.movie_part = None
        self.movie_options = [str(v) for v in (
            config.getfloat("model_zoom", 0., minval=0.),) + tuple(
                config.getintlist("bed_size", travel_size(config), count=2))
                + self.CANVAS]
        self.canvas = None
        self.spool = None
        self.spool_due = 0.
        self.spool_busy = False
        self.moonraker = config.get("moonraker_url", "http://127.0.0.1:7125")
        self.start = None
        self.homed_at = []
        self.home_command = None
        self.printer.register_event_handler("homing:homing_move_end",
                                            lambda move: self._tap())
        self.gcode.register_command("SCREEN_COMMAND_TEST", self.cmd_COMMAND_TEST,
                                    desc="Try rarely used display commands")
        self.gcode.register_command("SCREEN_SPEED_TEST", self.cmd_SPEED_TEST,
                                    desc="Compare the fast fill with the normal one")
        self.gcode.register_command("SCREEN_LINK_TEST", self.cmd_LINK_TEST,
                                    desc="Look for errors on the way to the display")
        self.gcode.register_command("SCREEN_FONT_TEST", self.cmd_FONT_TEST,
                                    desc="Show the new fonts of the display file")
        self.gcode.register_command("SCREEN_ROTATE_TEST", self.cmd_ROTATE_TEST,
                                    desc="Try to rotate the display")

    # ---- helpers ----

    def _now(self):
        return self.reactor.monotonic()

    def _status(self, name):
        obj = self.printer.lookup_object(name, None)
        return obj.get_status(self._now()) if obj is not None else {}

    def _job_active(self):
        return self.pd.status in ("printing", "paused")

    def _homed(self, axes="xyz"):
        homed = self._status("toolhead").get("homed_axes", "")
        return all(a in homed for a in axes)

    def _run(self, script, done=None):
        def callback(eventtime):
            error = None
            try:
                self.gcode.run_script(script)
            except self.printer.command_error as e:
                error = str(e)
            try:
                if done is not None:
                    done()
                if error:
                    self.show_popup(error)
            except Exception:
                logging.exception("e3v3se_ui: callback failed")
        self.reactor.register_callback(callback)

    def _background(self, work, done):
        def finish(result):
            try:
                done(result)
            except Exception:
                logging.exception("e3v3se_ui: background result failed")

        def run():
            try:
                result = work()
            except Exception as e:
                logging.info("e3v3se_ui: background job: %s", e)
                result = None
            self.reactor.register_async_callback(lambda e: finish(result))
        thread = threading.Thread(target=run)
        thread.daemon = True
        thread.start()

    def _thumb(self, path):
        if not path:
            return None
        if path in self.thumbs:
            return self.thumbs[path]
        if path in self.thumb_jobs:
            return None
        self.thumb_jobs.add(path)
        root = self.printer.lookup_object("virtual_sdcard").sdcard_dirname

        def done(thumb):
            self.thumb_jobs.discard(path)
            self.thumbs[path] = thumb
            while len(self.thumbs) > 4:
                self.thumbs.popitem(last=False)
            self.refresh()
        self._background(lambda: load_thumbnail(os.path.join(root, path)), done)
        return None

    def _movie(self, path):
        """Layer frames of a file; None while unknown, False if impossible."""
        if not path:
            return None
        if self.movie[0] == path:
            return self.movie[1]
        if self.movie_job is None:
            self.movie_job = path
            root = self.printer.lookup_object("virtual_sdcard").sdcard_dirname

            def done(movie):
                self.movie_job = self.movie_part = None
                self.movie = (path, movie or False)
                self.clocks[path] = movie.clock if movie else None
                while len(self.clocks) > 8:
                    self.clocks.popitem(last=False)
                self.refresh()

            def started(out):
                self.movie_part = out
            self._background(lambda: make_movie(
                os.path.join(root, path), self.movie_options, started), done)
        return None

    def _fetch(self, path, body=None):
        request = urllib.request.Request(
            self.moonraker + path, json.dumps(body).encode() if body else None,
            {"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=5) as reply:
            return json.loads(reply.read().decode())["result"]

    def _model_base(self):
        color = (self.spool or {}).get("color") if self.spool_color else None
        return readable(color) if color else self.accent

    def _poll_spool(self):
        if self.spool_busy or self._now() < self.spool_due:
            return
        self.spool_busy = True

        fetch = self._fetch

        def work():
            spool_id = fetch("/server/spoolman/status").get("spool_id")
            if spool_id is None:
                return {}
            spool = fetch("/server/spoolman/proxy", {
                "request_method": "GET", "path": "/v1/spool/%d" % spool_id})
            filament = spool.get("filament") or {}
            return {"id": spool_id, "material": filament.get("material") or "",
                    "name": filament.get("name") or "",
                    "color": parse_color(filament.get("color_hex")),
                    "left": spool.get("remaining_weight")}

        def done(result):
            self.spool_busy = False
            self.spool = result or None
            self.spool_due = self._now() + (600 if result is None else 30)
            self.refresh()
        self._background(work, done)

    def _spool_left(self):
        if not self.spool or self.spool["left"] is None:
            return ""
        return "%dg" % self.spool["left"]

    def _heater_max(self, name, margin, fallback):
        try:
            obj = self.printer.lookup_object(name)
            heater = obj.get_heater() if hasattr(obj, "get_heater") else obj.heater
            return int(heater.max_temp - margin)
        except Exception:
            return fallback

    def show(self, screen):
        self.screen = screen
        screen.created = self._now()
        self.drawn = {}
        self.lcd.clear()
        self.lcd.plain = False
        self.lcd.draw_rectangle(1, BLACK, 0, 0, self.W - 1, self.H - 1)
        self.lcd.redraw()

    def refresh(self):
        self.lcd.redraw()

    # ---- drawing ----

    def _image(self, name, x, y):
        lib, pic = IMAGES[name]
        self.lcd.draw_icon(True, lib, pic, x, y)

    def _text(self, x, y, text, color=WHITE, background=BLACK):
        if text:
            self.lcd.draw_string(True, TEXT_FONT, color, background, x, y,
                                 ascii_text(text))

    def _centered(self, y, text, color=GREY):
        self._text(8, y, ascii_text(text)[:self.COLS].center(self.COLS), color)

    def _put(self, key, signature, draw):
        if self.drawn.get(key) != signature:
            self.drawn[key] = signature
            draw()
            return True
        return False

    def _flush(self):
        if not self.started or self.checkkey == self.IconFinder:
            return
        s = self.screen
        if s.kind in ("rotate", "link", "commands", "speed"):
            return
        if s.kind == "saver":
            self._draw_saver(s)
            return
        if s.kind in ("view", "print"):
            s.title = "paused" if self.pd.status == "paused" else "printing"
        if not self._is_full(s):
            if self._put("header", (s.icon, s.title), lambda: self._draw_header(s)):
                self.drawn.pop("clock", None)
            clock = time.strftime("%H:%M")
            self._put("clock", clock, lambda: self._text(
                self.W - 48, 8, clock))
        getattr(self, "_draw_" + s.kind)(s)
        if s.kind not in STAGES:
            self._draw_footer(self.FOOTER_Y)
        elif s.page:
            self._draw_footer(self.PAGE_FOOTER_Y)

    def _is_full(self, s):
        """The model of a running print uses the whole upper part."""
        return s.kind == "view" and not s.page

    def _draw_header(self, s):
        self._image("i_" + s.icon, 8, 6)
        if "t_" + s.title in IMAGES:
            self._image("t_" + s.title, 35, 5)
        else:
            self._text(35, 8, s.title)
        if s.kind != "home":
            self.lcd.draw_rectangle(1, ORANGE, 0, 31, self.W - 1, 32)

    def _draw_footer(self, y):
        def frame():
            if self.screen.kind != "home":
                self.lcd.draw_rectangle(1, LINE, 0, y, self.W - 1, y)
            for x, icon in zip(self.FOOTER_X, ("nozzle", "bed", "speed")):
                self._image("i_" + icon, x, y + 5)
        self._put("footer", 1, frame)
        hot = self.pd.thermalManager["temp_hotend"][0]
        bed = self.pd.thermalManager["temp_bed"]
        texts = (
            (7, "%d/%d" % (hot["celsius"], hot["target"])),
            (7, "%d/%d" % (bed["celsius"], bed["target"])),
            (5, "%d%%" % round(self.pd.feedrate_percentage)))
        for x, (width, text) in zip(self.FOOTER_X, texts):
            x += 23
            text = text[:width].ljust(width)
            self._put(("footer", x), text, lambda x=x, t=text: self._text(
                x, y + 7, t))

    def _draw_tiles(self, y, strip, labels, sel, first):
        images = self._put(("strip", y), strip, lambda: self._image(
            strip, self.TILE_X[0], y))
        for n, label in enumerate(labels):
            on = sel == first + n
            x = self.TILE_X[n]

            def draw(x=x, on=on, label=label):
                for k in range(3):
                    self.lcd.draw_rectangle(0, ORANGE if on else PANEL,
                                            x + k, y + k, x + 63 - k, y + 63 - k)
                self._image(("c_" if on else "b_") + label, x - 2, y + 65)
            if images:
                self.drawn.pop(("tile", y, n), None)
            self._put(("tile", y, n), (on, label), draw)

    def _draw_home(self, s):
        """Six stored tiles. A turn of the knob repaints two and the name."""
        tiles = TILES[self.LAYOUT]
        for n, (name, x, y) in enumerate(tiles):
            kind = "pick_" if n == s.sel else "tile_"
            self._put(("tile", n), kind, lambda k=kind + name, x=x, y=y:
                      self._image(k, x, y))
        name = tiles[s.sel][0]
        x, y, note_y = self.NAME_AT
        self._put("name", name, lambda: self._image("name_" + name, x, y))
        note = ascii_text(self._home_note(name))[:self.COLS - 1].ljust(self.COLS - 1)
        self._put("note", note, lambda: self._text(x, note_y, note, ORANGE))

    def _home_note(self, name):
        message = self._message_text()
        if message:
            return message
        if name == "print":
            busy = self.pd.nozzleIsHeating() or self.pd.bedIsHeating()
            return "Heating" if busy else "Printer ready"
        if name == "filament" and self.spool:
            return " ".join(t for t in (self.spool["material"], self.spool["name"])
                            if t)[:20] + "  " + self._spool_left()
        return {"preheat": ", ".join(n.upper() for n, _ in self.presets),
                "filament": "Load, unload, spool",
                "control": "Move, heat, level", "settings": "Z offset, spool",
                "info": "Graph, mesh, sensors"}[name]

    def _draw_hundred(self, percent):
        """A hundred tiles, one for each percent, filled from the bottom."""
        old = self.drawn.get("hundred")
        if old == percent:
            return
        self.drawn["hundred"] = percent
        light = rgb(*[c + (255 - c) * 6 // 10 for c in self.accent])

        def color(n, percent):
            return ORANGE if n < percent else light if n == percent else EMPTY
        left, top = self.HUNDRED_AT
        rects = []
        for n in range(100):
            if old is None or color(n, old) != color(n, percent):
                x, y = left + 16 * (n % 10), top + 16 * (9 - n // 10)
                rects += [(color(n, percent), (x + 1, y, x + 12, y + 13)),
                          (color(n, percent), (x, y + 1, x + 13, y + 12))]
        self.lcd.art.extend(by_color(rects))
        self.lcd.kick()

    def _message_text(self):
        if self.display_status is not None:
            return self.display_status.message
        return self.message

    def _job(self):
        card = self._status("virtual_sdcard")
        if card.get("file_size"):
            clock = self.clocks.get(self.pd.file_name)
            self.progress = (time_part(clock, card.get("file_position", 0))
                             if clock else card.get("progress", 0.))
        percent = max(0, min(100, int(self.progress * 100)))
        return percent, self._status("print_stats").get("print_duration", 0.)

    def _shown_percent(self):
        """Like the print view: preparation first, then the print itself."""
        percent, elapsed = self._job()
        if elapsed <= 0 and self.pd.status == "printing" and self.start:
            percent = self.start.percent
        return percent, elapsed

    def _estimate(self, elapsed):
        """Time left and end time as text."""
        left = self._seconds_left(elapsed)
        if left is None:
            return "--", "--:--"
        return hhmm(left), time.strftime(
            "%H:%M", time.localtime(time.time() + left))

    def _seconds_left(self, elapsed):
        """From the slicer estimate and the file progress; None if unknown."""
        path, done = self.pd.file_name, self.progress
        if path and path not in self.estimates:
            if len(self.estimates) > 20:
                self.estimates.clear()
            self.estimates[path] = self._file_info(path).get("seconds")
        total = self.estimates.get(path)
        measured = None
        if done > 0.01 and elapsed > 30:
            measured = elapsed / done - elapsed
        if total:
            left = total * (1. - done)
            if measured is not None:
                left = left * (1. - done) + measured * done
        elif measured is not None:
            left = measured
        else:
            return None
        return left

    def _digits(self, x, y, text):
        for n, char in enumerate(text):
            if self.drawn.get(("digit", x, n)) != char:
                for m in range(n, len(text)):
                    self.drawn[("digit", x, m)] = text[m]
                    if text[m] == " ":
                        self.lcd.draw_rectangle(1, BLACK, x + 13 * m, y,
                                                x + 13 * m + 19, y + 19)
                    else:
                        self._image("d_%d" % "0123456789:-hm".index(text[m]),
                                    x + 13 * m, y)
                break

    # The print screens share one grid: model on the bed, progress bar, and a
    # block that depends on the screen. Those that are not about the running
    # print have a header and the file name over the top of the model.

    def _switch(self, kind):
        if self.screen.page:
            self._set_page(0)
        whole = "print" in (kind, self.screen.kind)
        self.screen.kind = kind
        self.screen.sel = 1
        if whole:
            self.show(self.screen)
            return
        self._clear_block()
        self.refresh()

    def _clear_block(self):
        for key in list(self.drawn):
            if isinstance(key, tuple) and key[0] in ("block", "digit"):
                del self.drawn[key]
        self.lcd.draw_rectangle(1, BLACK, 0, self.BLOCK_Y, 239, 319)

    def _set_page(self, page):
        """Swap the upper part of the print view."""
        self.screen.page = page
        for key in list(self.drawn):
            if key in ("header", "clock", "footer", "name", "bed", "model", "hint",
                       "graph") or (isinstance(key, tuple) and key[0] in (
                           "footer", "column", "detail")):
                del self.drawn[key]
        self.canvas = None
        self.lcd.art.clear()
        self.lcd.draw_rectangle(1, BLACK, 0, 0, 239, self.BAR_Y - 1)
        self.refresh()

    def _draw_stage(self, s, path, live):
        """Model on the bed; returns the layer as text when it is known."""
        name = os.path.splitext(os.path.basename(path or ""))[0]
        if not live:
            self._stage_name(name)
        movie = self._movie(path)
        thumb = None
        if movie is False or live and not movie:
            thumb = self._thumb(path)
        mode = "movie" if movie else "thumb" if thumb else "empty"
        base = self._model_base()

        def bed():
            self.canvas = None
            self.lcd.art.clear()
            if mode == "empty":
                self.lcd.draw_rectangle(1, BLACK, 0, self._stage_top(),
                                        self.MODEL_X * 2 - 1, self.BAR_Y - 1)
            else:
                self._draw_ground(movie if mode == "movie" else None)
        if self._put("bed", (mode, base, mode == "movie" and movie), bed):
            self.drawn.pop("model", None)
            self.drawn.pop("hint", None)
            self.drawn.pop("ground", None)
            self.drawn.pop("above", None)
        if mode == "movie":
            return self._draw_movie(movie, live, s.scrub)
        if mode == "thumb":
            thumb = self._thumb(path)
            if live or s.kind == "done":
                self._draw_progress(thumb, self.progress if live else 1.)
            else:
                self._put("model", 1, lambda: self._paint(thumb.preview(), thumb))
        elif movie is False and path in self.thumbs:
            self._put("ground", 1, lambda: self._draw_ground(None))
            self._put("hint", 1, lambda: self._stage_hint(
                "No preview in file"))
        else:
            self._draw_loading(s)
        return "", ""

    def _draw_loading(self, s):
        """A cube on the bed that fills up while the layers are calculated."""
        percent = 0
        if self.movie_job is not None and self.movie_part:
            try:
                with open(self.movie_part, "rb") as f:
                    percent = min(99, int(f.read(3) or 0))
            except (OSError, ValueError):
                percent = 99  # the result has just replaced the number
        percent = max(percent, self.drawn.get("percent", 0))
        self.drawn["percent"] = percent
        self._again(.25)
        if self._now() - s.created < LOADING_WAIT:
            return  # small files are ready before this page would be readable
        self._put("ground", 1, lambda: self._draw_ground(None))
        text = "Reading file... %2d%%" % percent
        self._put("hint", text, lambda: self._stage_hint(text))
        height = 44 * percent // 100
        old, new = self.drawn.get("model"), loading_cube(height)
        if old == height:
            return
        self.drawn["model"] = height
        before = (loading_cube(old) if old is not None else
                  [[None] * len(row) for row in new])
        colors = model_palette(self._model_base())
        rows = [[None if a == b or b is None else colors[b] for a, b in zip(p, q)]
                for p, q in zip(before, new)]
        x, y = self.MODEL_X - 36, self.BED_Y + 56 - 62
        self.lcd.art.extend(sweep((
            (color, (x + a, y + b, x + c, y + d))
            for color, (a, b, c, d) in find_rects(rows, 0)), True))

    def _stage_name(self, name):
        self._put("name", name, lambda: self._centered(33, name))

    def _stage_hint(self, text):
        self._centered(60, text)

    def _draw_ground(self, movie):
        """The bed: one stored picture, or the repeating grid of a close view."""
        top = self._stage_top()
        if movie and movie.zoomed:
            self._draw_grid(movie.grid, top)
        else:
            self.lcd.draw_rectangle(1, BLACK, 0, top, self.MODEL_X * 2 - 1,
                                    self.BAR_Y - 1)
            self._image("r_bed", self.BED_X, self.BED_Y)
            self.drawn.pop("bar", None)

    def _draw_grid(self, grid, top):
        """Four stored pictures cover the whole area; the grid repeats."""
        cell, ox, oy = grid
        oy += self._stage_shift()
        step = cell // 4
        for y in (top and 48, self.GRID_Y):
            for x in self.GRID_X:
                rows, low = divmod(oy - y, step)
                part = (ox - x - cell // 2 * rows) % cell
                self._image("q_%d_%d" % (cell, part) + ("_%d" % low if low else ""),
                            x, y)
        if top:
            self.lcd.draw_rectangle(1, BLACK, 0, 48, 239, 48)
        self.lcd.draw_rectangle(1, BLACK, 0, self.BAR_Y, self.W - 1,
                                self.BLOCK_Y - 1)
        self.drawn.pop("bar", None)

    def _stage_shift(self):
        """Close views move down where a title covers the top."""
        return 0 if self._is_full(self.screen) else TITLE_H // 2

    def _stage_top(self):
        return 0 if self._is_full(self.screen) else TITLE_H

    def _draw_movie(self, movie, live, scrub=None):
        layer, frame = len(movie.layers) - 1, len(movie.frames) - 1
        if scrub is not None:
            layer, frame = movie.find(layer=scrub)
        elif live:
            layer, frame = movie.find(
                self._status("virtual_sdcard").get("file_position", 0))
        elif (self.screen.kind == "done" and self.animations
              and self.screen.replay is not False):
            started = self.canvas and self.canvas[0] is not None
            frame = self._replay(frame) if started and not self.wipe else 0
        if self.canvas is None:
            self.canvas, self.wipe = (None, movie.blank()), None
        first = self.canvas[0] is None
        if self.animations and (first or self.drain and self.canvas[0] != frame):
            self._begin_wipe(movie, frame, first)
        self.drain = False
        if self.wipe:
            self._step_wipe(movie)
        elif self.canvas[0] is None or self.canvas[0] != frame and not self.lcd.art:
            self._paint_canvas(movie, frame, movie.image(frame))
        return "Layer %d" % max(0, layer + 1), "of %d" % len(movie.layers)

    def _begin_wipe(self, movie, frame, upwards):
        """Change the model row by row, in the same time for every size."""
        image, width = movie.image(frame), movie.width
        if upwards:
            # The bed comes first and at once
            bed = len(model_palette((0, 0, 0))) - 4
            self._paint_canvas(movie, -1, image.translate(bytes(
                v if v >= bed else 0 for v in range(256))))
        old = self.canvas[1]
        rows = [y for y in range(len(image) // width) if
                old[y * width:(y + 1) * width] != image[y * width:(y + 1) * width]]
        self.wipe = [None, old, image, frame, upwards, min(rows, default=0),
                     max(rows, default=0) + 1]

    def _step_wipe(self, movie):
        begun, old, new, frame, upwards, top, bottom = self.wipe
        if not self.lcd.art:
            if begun is None:
                begun = self.wipe[0] = self._now()
            part = (self._now() - begun) / (GROW_TIME if upwards else DRAIN_TIME)
            if part >= 1.:
                self.wipe = None
                self._paint_canvas(movie, frame, new)
                self.refresh()
                return
            part *= part * (3. - 2. * part)  # soft start and end
            if upwards:
                edge = int(bottom - (bottom - top) * part) * movie.width
                image = old[:edge] + new[edge:]
            else:
                edge = int(top + (bottom - top) * part) * movie.width
                image = new[:edge] + old[edge:]
            self._paint_canvas(movie, -1, image)
        self._again(.04)

    def _again(self, delay):
        """Draw the next step of an animation, unless the screen changes."""
        s, reactor = self.screen, self.printer.get_reactor()

        def step(eventtime):
            if self.screen is s:
                self.refresh()
        reactor.register_callback(step, reactor.monotonic() + delay)

    def _replay(self, last):
        """A finished print grows once more, from the first to the last layer."""
        s, now = self.screen, self._now()
        if s.replay is None:
            s.replay = now
        part = (now - s.replay) / REPLAY_TIME
        if part >= 1.:
            s.replay = False
            return last
        self._again(.12)
        return int(last * part)

    def _paint_canvas(self, movie, key, image):
        colors = model_palette(self._model_base())
        shift = self._stage_shift() if movie.zoomed else 0
        rects = [(color, (a, b + shift, c, d + shift)) for color, (a, b, c, d) in
                 movie.changes(self.canvas[1], image, colors,
                               self._stage_top() - shift, self.BAR_Y - shift)]
        if self.canvas[0] is None:
            # The bed at once, then the model from the bottom to the top
            ground = [r for r in rects if r[0] in colors[-4:]]
            self.lcd.art.extend(by_color(ground))
            self.lcd.art.extend(sweep(
                [r for r in rects if r[0] not in colors[-4:]], True))
        else:
            self.lcd.art.extend(
                sweep(rects) if len(rects) > 240 else by_color(rects))
        self.canvas = (key, image)

    def _draw_progress(self, thumb, progress):
        line = int(round(thumb.height * (1. - progress)))
        last = self.drawn.get("model")
        if line == last:
            return
        self.drawn["model"] = line
        if last is None:
            top, bottom = 0, thumb.height
        else:
            top, bottom = min(line, last), max(line, last)
        self._paint(thumb.progress(top, bottom, line, self._model_base()), thumb)

    def _pair(self, key, y, left, right, left_color, right_color):
        """One row of text with a left and a right part."""
        room = 28 - len(right[:28])
        left = left[:room].ljust(room)
        self._put(("block", key), (left, right, left_color, right_color), lambda: (
            self._text(8, y, left, left_color),
            self._text(8 + 8 * room, y, right[:28], right_color)))

    def _block_row(self, left, right, left_color=GREY, right_color=GREY, y=ROW_Y1):
        self._pair("row", y, left, right, left_color, right_color)

    def _draw_bar(self, percent, path=None, box=None):
        """Progress bar; planned pauses of a file show as white marks."""
        marks = tuple(sorted(self._pauses(path)))
        x0, y0, x1, y1 = box or (0, self.BAR_Y, self.W - 1, self.BLOCK_Y - 1)

        def draw():
            self.lcd.draw_rectangle(1, PANEL, x0, y0, x1, y1)
            if percent:
                self.lcd.draw_rectangle(1, ORANGE, x0, y0,
                                        x0 + (x1 - x0) * percent // 100, y1)
            for layer in marks:
                if self.screen.scrub is not None:
                    part = (layer + 1.) / len(self.movie[1].layers)
                else:
                    part = self.gate.targets[layer] / float(max(
                        1, os.path.getsize(self.gate.path)))
                x = x0 + int((x1 - x0 - 1) * min(1., part))
                self.lcd.draw_rectangle(1, WHITE, x, y0, x + 1, y1)
        self._put("bar", (percent, marks), draw)

    def _draw_percent(self, percent, caption, digits):
        def picture():
            self.lcd.draw_icon(True, PERCENT_LIB, PERCENT_BASE + percent, 140, 228)
            self.drawn.pop("bar", None)
        if self._put(("block", "percent"), percent, picture):
            self.drawn.pop(("block", "info"), None)
        self._draw_bar(percent, self.pd.file_name if self._job_active() else None)
        self._put(("block", "caption"), caption,
                  lambda: self._image("g_" + caption, 8, 240))
        self._digits(7, 266, digits.replace(" ", "")[:7].ljust(7))

    def _info_row(self, left, right, left_color=GREY, right_color=GREY):
        self._pair("info", 298, left, right, left_color, right_color)

    def _draw_tile_frames(self, count, sel, y=TILE_Y):
        for n in range(count):
            on = n == sel

            def frame(x=self.TILE_X[n], color=ORANGE if on else PANEL):
                for k in range(3):
                    self.lcd.draw_rectangle(0, color, x + k, y + k,
                                            x + 63 - k, y + 63 - k)
            self._put(("block", "tile", n), on, frame)

    def _draw_view(self, s):
        percent, elapsed = self._job()
        ready = elapsed > 0 or self.pd.status != "printing"
        if self.drawn.get(("block", "ready")) not in (None, ready):
            self._clear_block()
        self.drawn[("block", "ready")] = ready
        remain, ends = self._estimate(elapsed)
        if s.page == 1:
            self._draw_hundred(percent if ready else self._start_percent())
            row = self._layer_row()
        elif s.page == 2:
            row = self._draw_plot()
        elif s.page == 3:
            row = self._draw_details(elapsed)
        else:
            row = self._draw_stage(s, self.pd.file_name, True)
        if ready:
            self._draw_percent(percent, "remaining", remain)
            message = self._message_text()
            if s.page == 2:
                self._info_row(*row)
            elif message:
                self._info_row(message, "", WHITE)
            else:
                layer, ends = " ".join(row), "Ends " + ends
                if len(layer) + len(ends) > 26:
                    layer = layer.replace(" of ", "/")
                self._info_row(layer, ends)
        else:
            self._draw_getting_ready()
        self._put(("block", "dots"), s.page, lambda: [
            self.lcd.draw_rectangle(1, ORANGE if n == s.page else LINE,
                                    234, 260 + 8 * n, 237, 263 + 8 * n)
            for n in range(PAGES)])

    # ---- before the first line ----

    def handle_ready(self):
        # Klipper sends no event when Z is homed with a probe, so follow G28
        if self.home_command is None:
            self.home_command = self.gcode.register_command("G28", None)
            if self.home_command is not None:
                self.gcode.register_command("G28", self._cmd_home)
        super().handle_ready()

    def _cmd_home(self, gcmd):
        self._note_homing(False)
        self.home_command(gcmd)
        self._note_homing(True)

    def _note_homing(self, finished):
        try:
            if finished and not self._homed("z"):
                return
            self.homed_at = self.homed_at[-9:] + [(self._now(), finished)]
            if self.start is not None:
                self.start.homing(self._now(), finished)
        except Exception:
            logging.exception("e3v3se_ui: could not follow the homing")

    def _tap(self):
        if self.start is not None:
            self.start.tap()

    def _heaters(self):
        hot = self.pd.thermalManager["temp_hotend"][0]
        bed = self.pd.thermalManager["temp_bed"]
        return {"bed": (bed["celsius"], bed["target"]),
                "nozzle": (hot["celsius"], hot["target"])}

    def _mesh(self):
        """Active mesh and the number of touches a new one takes."""
        bed_mesh = self.printer.lookup_object("bed_mesh", None)
        try:
            mesh = bed_mesh.get_mesh()
        except AttributeError:
            return None, 0
        try:
            points = len(bed_mesh.bmc.probe_helper.probe_points)
        except (AttributeError, TypeError):
            points = 0
        settings = self._status("configfile").get("settings", {})
        for name in ("bltouch", "probe"):
            points *= int(settings.get(name, {}).get("samples", 1))
        return mesh, points

    def _begin_start(self):
        """Watch a print that has just been started."""
        steps, goals, learned = [], {}, {}
        try:
            config = self._status("configfile").get("config", {})
            macros = {name[12:].strip().upper(): section.get("gcode", "")
                      for name, section in config.items()
                      if name.lower().startswith("gcode_macro ")}
            root = self.printer.lookup_object("virtual_sdcard").sdcard_dirname
            steps, goals = plan_start(start_commands(
                os.path.join(root, self.pd.file_name)), macros)
        except Exception:
            logging.exception("e3v3se_ui: could not read the start of the file")
        try:
            with open(os.path.expanduser(LESSONS)) as f:
                learned = {key: float(value) for key, value in json.load(f).items()
                           if key in PrintStart.USUAL and 0 < value < 3600}
        except (OSError, ValueError, TypeError, AttributeError):
            pass
        now = self._now()
        temps = {name: value[0] for name, value in self._heaters().items()}
        self.start = PrintStart(now, steps, goals, temps, self._mesh()[0], learned)
        for when, finished in self.homed_at:
            if when > now - 2.:
                self.start.homing(when, finished)

    def _start_percent(self):
        if self.start is None:
            self._begin_start()
            self._watch_start()
        return self.start.percent if self.start is not None else 0

    def _start_step(self):
        """What the printer is doing right now, in one word."""
        start = self.start
        for step, name in (("homing", "Homing"), ("mesh", "Leveling"),
                           ("load", "Loading mesh"), ("nozzle", "Heating"),
                           ("bed", "Heating")):
            if start and step in start.active and step not in start.done:
                return name
        return ""

    def _watch_start(self):
        if self._status("print_stats").get("print_duration", 0.) <= 0.:
            self.start.update(self._now(), self._heaters(), *self._mesh())
            return
        lessons, self.start = self.start.lessons(self._now()), None
        if not lessons:
            return
        try:
            path = os.path.expanduser(LESSONS)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w") as f:
                json.dump(lessons, f)
        except OSError:
            logging.exception("e3v3se_ui: could not save the start times")

    def _draw_getting_ready(self):
        """Heating, homing and leveling before the first line is printed."""
        if self.start is None:
            self._begin_start()
            self._watch_start()
            if self.start is None:
                return
        start, places = self.start, []
        if self.drawn.get(("block", "skipped"), start.skipped) != start.skipped:
            self._clear_block()
        self.drawn[("block", "skipped")] = set(start.skipped)
        for n, (step, name) in enumerate((("bed", "Bed"), ("nozzle", "Nozzle"))):
            value, target = self._heaters()[step]
            goal = start.goals.get(step, 0.)
            text = "%s %d/%d" % (name, value, goal) if goal else name
            if step in start.done:
                text = "%s %d" % (name, goal)
            places.append((step, step, text, 8, 260 + 30 * n, 14))
        names = {"homing": ("home", "Homing"), "mesh": ("mesh", "Leveling"),
                 "load": ("mesh", "Mesh")}
        shown = [step for step in start.steps[2:] if step not in start.skipped]
        for n, step in enumerate(shown):
            places.append((step,) + names[step] + (
                148, 260 + 30 * (n if len(shown) == 2 else 1), 8))
        self._start_steps(places)
        self._draw_bar(start.percent)
        note = "%d%%" % start.percent
        if start.learned and start.left is not None:
            note = "%s  %s" % (self._minutes_left(), note)
        self._block_row("Getting ready", note, ORANGE)

    def _minutes_left(self):
        minutes = int(self.start.left / 60. + .5)
        return "~%d min" % minutes if minutes else "<1 min"

    def _start_steps(self, places):
        start = self.start
        for step, icon, text, x, y, width in places:
            done, active = step in start.done, step in start.active
            icon = "i_ok" if done else "i_" + icon
            color = WHITE if done or active else GREY
            self._put(("block", "icon", step), icon,
                      lambda i=icon, x=x, y=y: self._image(i, x, y))
            text = text[:width]
            if step != "homing":
                text = text.ljust(width)
            self._put(("block", "step", step), (text, color),
                      lambda x=x, y=y, t=text, c=color:
                      self._text(x + 24, y + 2, t, c))

    def _draw_details(self, elapsed):
        """Live numbers of the running print."""
        move = self._status("gcode_move")
        motion = self._status("motion_report")
        stats = self._status("print_stats")
        flow = max(0., motion.get("live_extruder_velocity") or 0.) * 2.405
        position = move.get("gcode_position") or (0, 0, 0)
        used = "%.2f m" % ((stats.get("filament_used") or 0.) / 1000.)
        lines = (
            ("Speed", "%d mm/s" % (motion.get("live_velocity") or 0.)),
            ("Flow", "%.1f mm3/s" % flow),
            ("Height", "%.2f mm" % position[2]),
            ("Fan", "%d%%" % round((self._status("fan").get("speed") or 0) * 100)),
            ("Speed setting", "%d%%" % round(move.get("speed_factor", 1.) * 100)),
            ("Flow setting", "%d%%" % round(move.get("extrude_factor", 1.) * 100)),
            ("Filament used", used),
            ("Elapsed", hhmm(elapsed)))
        if self.spool:
            lines += (("Spool", " ".join((self.spool["material"][:5],
                                          self._spool_left()))),)
        for n, (name, value) in enumerate(lines):
            y = 38 + 17 * n
            self._put(("detail", n), name,
                      lambda y=y, t=name: self._text(8, y, t, GREY))
            value = value.rjust(11)
            self._put(("detail", n, "value"), value,
                      lambda y=y, t=value: self._text(self.VALUE_X, y, t))
        return self._layer_row()

    def _layer_row(self):
        movie = self._movie(self.pd.file_name)
        if not movie:
            return "", ""
        layer = movie.find(self._status("virtual_sdcard").get("file_position", 0))[0]
        return "Layer %d" % max(0, layer + 1), "of %d" % len(movie.layers)

    def _draw_done(self, s):
        elapsed = self._status("print_stats").get("print_duration", 0.)
        self._draw_stage(s, s.path, False)
        self._draw_percent(100, "elapsed", hhmm(elapsed))
        self._info_row("Finished", "Click: options", ORANGE)

    def _draw_again(self, s):
        self._draw_stage(s, s.path, False)
        self._draw_bar(100)
        self._put(("block", "strip"), 1, lambda: self._image("r_again", 16, TILE_Y))
        self._draw_tile_frames(2, s.sel)
        self._block_row(("Print again", "Close")[s.sel], "Finished", ORANGE)

    def _print_facts(self, elapsed):
        """Lines that take turns on the screen with the buttons."""
        facts, path = [], self.pd.file_name
        movie, left = self._movie(path), self._seconds_left(elapsed)
        paused = self.pd.status == "paused"
        if paused and self.paused_at is not None:
            facts.append(("Paused before", "Layer %d" % (self.paused_at + 1)))
        if left is not None:
            if not paused:
                end = time.localtime(time.time() + left)
                days = (datetime.date(*end[:3]) - datetime.date.today()).days
                day = ("Today at", "Tomorrow")[days] if days < 2 else (
                    time.strftime("%a at", end))
                facts.append(("Print will end", day + time.strftime(" %H:%M", end)))
            facts.append(("Remaining time", hhmm(left)))
        facts.append(("Printing time", hhmm(elapsed)))
        if movie:
            layer = movie.find(
                self._status("virtual_sdcard").get("file_position", 0))[0]
            facts.append(("Layer", "%d of %d" % (
                max(0, layer + 1), len(movie.layers))))
        if self.spool:
            facts.append(("Filament left", " ".join(
                (self.spool["material"][:5], self._spool_left()))))
        return facts

    def _draw_print(self, s):
        percent, elapsed = self._shown_percent()
        path = self.pd.file_name
        name = os.path.splitext(os.path.basename(path or ""))[0]
        name = ascii_text(self._message_text() or name)
        if len(name) > 28:
            name += "   "
            start = max(0, self.marquee - 1) * 3 % len(name)
            name = (name[start:] + name)[:28]
        self._put("name", name, lambda: self._text(8, 41, name.ljust(28)))
        self._draw_bar(percent, path, (8, 63, 231, 72))
        self._put(("block", "percent"), percent, lambda: self.lcd.draw_icon(
            True, PERCENT_LIB, PERCENT_BASE + percent, 140, 77))
        facts = self._print_facts(elapsed)
        turn = int((self._now() - s.created) / INFO_TIME) % len(facts)
        caption, value = facts[turn]
        self._put("caption", caption, lambda: self._text(
            8, 90, caption[:15].ljust(15), GREY))
        self._put("value", value, lambda: self._text(8, 110, value[:15].ljust(15)))

        def dots():
            self.lcd.draw_rectangle(1, BLACK, 8, 134, 80, 138)
            for n in range(len(facts)):
                self.lcd.draw_rectangle(1, WHITE if n == turn else LINE,
                                        8 + 9 * n, 134, 12 + 9 * n, 138)
        self._put("turn", (turn, len(facts)), dots)
        paused = self.pd.status == "paused"
        self._draw_tiles(180, "r_paused" if paused else "r_print",
                         ("tune", "resume" if paused else "pause", "stop"), s.sel, 0)

    def _draw_start(self, s):
        self._draw_stage(s, s.path, False)

        def tiles():
            y = TILE_Y
            self._image("r_home1", 16, y)
            self.lcd.draw_rectangle(1, BLACK, 80, y, 239, y + 63)
            self.lcd.draw_rectangle(1, PANEL, 88, y, 151, y + 63)
            self.lcd.draw_rectangle(1, WHITE, 116, y + 29, 137, y + 34)
            for k in range(14):
                self.lcd.draw_rectangle(1, WHITE, 104 + k, y + 31 - k,
                                        104 + k, y + 32 + k)
        self._put(("block", "strip"), 1, tiles)
        self._draw_tile_frames(2, s.sel)
        info, left = s.info, self.spool["left"] if self.spool else None
        short = left is not None and info.get("grams", 0) > left
        grams = "%dg" % round(info["grams"]) if info.get("grams", 0) >= .5 else ""
        lines = ((info.get("time", ""), WHITE),
                 (" ".join(t for t in (info.get("type", ""), grams) if t), WHITE),
                 (self._spool_left() and self._spool_left() + " left",
                  ORANGE if short else GREY))
        for n, (text, color) in enumerate(lines):
            text = text[:9].rjust(9)
            self._put(("block", "info", n), (text, color),
                      lambda y=TILE_Y + 4 + 20 * n, t=text, c=color:
                      self._text(160, y, t, c))

        def info_frame(color=ORANGE if s.sel == 2 else BLACK):
            self.lcd.draw_rectangle(0, color, 156, TILE_Y, 236, TILE_Y + 63)
        self._put(("block", "info frame"), s.sel == 2, info_frame)
        if s.scrub is not None:
            total = len(self.movie[1].layers)
            self._draw_bar(100 * (s.scrub + 1) // total, s.path)
            self._block_row("Layer %d" % (s.scrub + 1), "of %d" % total, ORANGE)
            return
        self._draw_bar(0, s.path)
        pauses = len(self._pauses(s.path))
        self._block_row(("Print", "Back", "Show layers")[s.sel],
                        "Not enough!" if short else
                        "%d pause%s" % (pauses, "" if pauses == 1 else "s")
                        if pauses else info.get("layer", ""),
                        ORANGE, ORANGE if short else GREY)

    def _paint(self, rects, thumb):
        x, y = self.MODEL_X - thumb.width // 2, self.BED_Y + 90 - thumb.height
        self.lcd.art.extend(by_color((color, (x + a, y + b, x + c, y + d))
                                     for color, (a, b, c, d) in rects))

    def _draw_menu(self, s):
        first, cols = self._first_row(s), self.COLS
        for n, line in enumerate(self._menu_lines(s.lines, first)):
            self._put(("line", n), line,
                      lambda n=n, t=line: self._text(
                          8, 40 + 18 * n,
                          t[:cols].ljust(cols) if s.tick else t[:cols]))
        visible = self.ROWS - first
        if s.sel < s.top:
            s.top = s.sel
        elif s.sel >= s.top + visible:
            s.top = s.sel - visible + 1
        for slot in range(visible):
            index = s.top + slot
            y = ROW_Y + ROW_H * (first + slot)
            if index >= len(s.rows):
                self._put(("row", slot), None if not self.drawn.get(("row", slot))
                          else "", lambda y=y: self.lcd.draw_rectangle(
                              1, BLACK, 0, y, self.W - 1, y + 31))
                continue
            row = s.rows[index]
            on = index == s.sel
            editing = on and s.edit is not None
            value = ""
            if row.value is not None:
                value = row.value.fmt % (s.edit if editing else row.value.get())
            elif row.note:
                value = row.note() if callable(row.note) else row.note
            signature = (index, on, editing, value)
            if self._put(("row", slot), signature,
                         lambda a=(y, row, on, editing, value): self._draw_row(*a)):
                self.drawn.pop("scroll", None)
                if on:
                    self.drawn.pop("marquee", None)
            limit = self._text_limit(row, value)
            if on and row.text and len(row.text) > limit:
                text = ascii_text(row.text) + "   "
                start = self.marquee * 3 % len(text)
                part = (text + text)[start:start + limit]
                self._put("marquee", part, lambda y=y, t=part: self._text(
                    35, y + 7, t, BLACK, ORANGE))
        if len(s.rows) > visible:
            def scrollbar():
                top = ROW_Y + ROW_H * first
                size = ROW_H * visible - 2
                self.lcd.draw_rectangle(1, PANEL, self.W - 3, top, self.W - 1,
                                        top + size)
                self.lcd.draw_rectangle(
                    1, GREY, self.W - 3, top + size * s.top // len(s.rows), self.W - 1,
                    top + size * (s.top + visible) // len(s.rows))
            self._put("scroll", s.top, scrollbar)

    def _text_limit(self, row, value):
        if row.more:
            return self.COLS - 6
        return self.COLS - 3 - (len(value) + 1 if value else 0)

    def _first_row(self, s):
        return s.first_row

    def _menu_lines(self, lines, first):
        return lines

    def _draw_row(self, y, row, on, editing, value):
        back = ORANGE if on else BLACK
        self.lcd.draw_rectangle(1, back, 0, y, self.W - 1, y + 30)
        self._image(("s_" if on else "i_") + row.icon, 8, y + 5)
        if row.swatch is not None:
            self.lcd.draw_rectangle(1, WHITE, 8, y + 5, 27, y + 24)
            self.lcd.draw_rectangle(1, row.swatch, 10, y + 7, 25, y + 22)
        if row.label:
            self._image(("m_" if on else "l_") + row.label, 35, y)
        else:
            self._text(35, y + 7, ascii_text(row.text)[:self._text_limit(row, value)],
                       BLACK if on else WHITE, back)
        if value:
            x = self.W - 8 - CHAR_W * len(value)
            if editing:
                self.lcd.draw_rectangle(1, BLACK, x - 6, y + 3, self.W - 3, y + 27)
                self._text(x, y + 7, value, WHITE, BLACK)
            else:
                self._text(x, y + 7, value, BLACK if on else GREY, back)
        elif row.more:
            self._image("s_more" if on else "i_more", self.W - 26, y + 5)
        self.lcd.draw_rectangle(1, BLACK if on else PANEL, 8, y + 31, self.W - 9,
                                y + 31)

    def _draw_saver(self, s):
        clock = time.strftime("%H:%M")
        x = self.W // 2 - sum(BIG_DIGITS[c][0] for c in clock) // 2
        old = self.drawn.get("saver", " " * 5)
        y, rule_y, date_y, temp_y = self.SAVER_Y
        for n, char in enumerate(clock):
            width, rects = BIG_DIGITS[char]
            if old[n] != char:
                self.lcd.art.append((BLACK, (x, y, x + width - 1, y + 63)))
                data = bytes.fromhex(rects)
                for k in range(0, len(data), 4):
                    a, b, c, d = data[k:k + 4]
                    self.lcd.art.append((WHITE, (x + a, y + b, x + c, y + d)))
            x += width
        self.drawn["saver"] = clock
        date = time.strftime("%A, %d %B")
        self._put("date", date, lambda: self._centered(date_y, date))
        self._put("rule", 1, lambda: self.lcd.draw_rectangle(
            1, ORANGE, self.W // 2 - 20, rule_y, self.W // 2 + 19, rule_y + 1))
        hot = self.pd.thermalManager["temp_hotend"][0]["celsius"]
        bed = self.pd.thermalManager["temp_bed"]["celsius"]
        temps = "Nozzle %d  Bed %d" % (hot, bed)
        self._put("temps", temps, lambda: self._centered(temp_y, temps))

    def _draw_plot(self):
        data = list(self.history)
        hot = self.pd.thermalManager["temp_hotend"][0]
        bed = self.pd.thermalManager["temp_bed"]
        peak = max([60, hot["target"], bed["target"]] + [max(p) for p in data])
        scale = (int(peak) // 50 + 1) * 50

        def y_of(value):
            return 194 - int(148 * max(0., min(1., value / float(scale))))
        if self._put("graph", scale, lambda: self.lcd.draw_rectangle(
                1, BLACK, 0, 36, 239, 196)):
            for column in range(112):
                self.drawn.pop(("column", column), None)
            self._text(8, 36, str(scale), GREY)
        layers, steps = ([], [], [], []), (scale // 2, 0)
        for n in range(len(data)):
            column = 112 - len(data) + n
            now, before = data[n], data[max(0, n - 1)]
            spans = tuple((min(y_of(a), y_of(b)) - 1, max(y_of(a), y_of(b)))
                          for a, b in zip(now, before))
            key = ("column", column)
            if self.drawn.get(key) == spans:
                continue
            x = 8 + 2 * column
            if key in self.drawn:
                layers[0].append((BLACK, (x, 53, x + 1, 194)))
            self.drawn[key] = spans
            layers[1].extend((LINE, (x, y_of(v), x + 1, y_of(v))) for v in steps)
            layers[2].append((BLUE, (x, spans[1][0], x + 1, spans[1][1])))
            layers[3].append((ORANGE, (x, spans[0][0], x + 1, spans[0][1])))
        if not self.lcd.art:
            for layer in layers:
                self.lcd.art.extend(layer)
        else:
            for n in range(112):
                self.drawn.pop(("column", n), None)
        return ("Nozzle %d/%d" % (hot["celsius"], hot["target"]),
                "Bed %d/%d" % (bed["celsius"], bed["target"]), ORANGE, BLUE)

    def _draw_graph(self, s):
        self._block_row(*self._draw_plot(), y=197)
        self._put("hint", 1, lambda: (
            self._centered(228, "Last 7 minutes"),
            self._centered(262, "Click: back")))

    def _draw_mesh(self, s):
        status = self._status("bed_mesh")
        matrix = status.get("probed_matrix") or [[]]
        if not matrix[0]:
            self._put("name", "", lambda: self._centered(36, "No mesh loaded"))
            self._put("bed", 1, lambda: self._image("r_bed", 16, 80))
            low = high = None
        else:
            low = min(min(row) for row in matrix)
            high = max(max(row) for row in matrix)
            name = "Profile: " + (status.get("profile_name") or "unsaved")
            self._put("name", name, lambda: self._centered(36, name))
            copy = [list(row) for row in matrix]
            if self.drawn.get("bed") != copy:
                self.drawn["bed"] = copy

                def done(pixels):
                    if pixels is None or self.screen is not s:
                        return
                    rows = [[MESH_COLORS[v] if v else None
                             for v in pixels[k:k + 208]]
                            for k in range(0, len(pixels), 208)]
                    self.lcd.art.clear()
                    self.lcd.draw_rectangle(1, BLACK, *self.MESH_AREA)
                    dx, dy = self.MESH_AT
                    self.lcd.art.extend(by_color(
                        (color, (dx + a, dy + b, dx + c, dy + d))
                        for color, (a, b, c, d) in find_rects(rows, 0)))
                    self.refresh()
                self._background(lambda: render_mesh(copy, 208, 144), done)

            def legend(y=self.MESH_SCALE_Y):
                for n in range(9):
                    self.lcd.draw_rectangle(1, MESH_COLORS[n + 1], 8 + 25 * n, y,
                                            32 + 25 * n if n < 8 else 231, y + 7)
            self._put(("block", "legend"), 1, legend)
        self._mesh_block(s, low, high)

    def _mesh_block(self, s, low, high):
        self._put(("block", "strip"), 1, lambda: self._image("r_mesh", 16, 225))
        self._draw_tile_frames(2, s.sel, 225)
        lines = ("", "", "") if low is None else (
            "High", "%+.3f" % high, "Low %+.2f" % low)
        for n, text in enumerate(lines):
            self._put(("block", "info", n), text, lambda y=229 + 20 * n, t=text:
                      self._text(160, y, t[:9].rjust(9),
                                 GREY if t == "High" else WHITE))
        self._block_row(("Measure bed", "Back")[s.sel],
                        "" if low is None else "%.3f mm" % (high - low), ORANGE,
                        y=197)

    def _draw_skip(self, s):
        """Whole model with the chosen part highlighted."""
        movie = self.movie[1]
        gone = self._status("exclude_object").get("excluded_objects", [])
        name = s.parts[s.sel] if s.sel < len(s.parts) else None
        self._stage_name("Turn to choose a part")

        def bed():
            self.canvas = (None, movie.blank())
            self._draw_ground(movie)
        self._put("bed", 1, bed)
        self._draw_bar(0)
        key = (name, len(gone))
        if self.canvas[0] is None or self.canvas[0] != key and not self.lcd.art:
            shift = [0] * 256
            for n, part in enumerate(movie.names):
                shift[n + 1] = 14 if part in gone else 0 if part == name else -7
            shift[0] = -7
            full = movie.image(len(movie.frames) - 1)
            image = bytes(v + shift[o] if 0 < v < BED_VALUE else v
                          for v, o in zip(full, movie.owners))
            self._paint_canvas(movie, key, image)
        title = "Back" if name is None else part_name(name)
        count = "" if name is None else "%d of %d" % (s.sel + 1, len(s.parts))
        self._skip_block(title, count, (
            "Click: go back" if name is None else
            "Already skipped" if name in gone else "Click: skip this part"))

    def _skip_block(self, title, count, hint):
        self._block_row(title, count, ORANGE)
        self._put(("block", "hint"), hint, lambda: self._centered(272, hint, WHITE))

    def _draw_probe(self, s):
        status = self.manual_probe.status
        z = status.get("z_position")
        text = "Z %.3f" % z if z is not None else "Z ---"
        step = "Step %.2f mm" % self.MANUAL_PROBE_STEPS[self.manual_probe_step_index]
        self._put("z", text, lambda: self._centered(self.PROBE_Y[0], text, WHITE))
        self._put("step", step, lambda: self._centered(self.PROBE_Y[1], step, ORANGE))

        def hints():
            for n, hint in enumerate(("Turn: move nozzle", "Click: change step",
                                      "Hold: save position")):
                self._centered(self.PROBE_Y[2] + 22 * n, hint)
        self._put("hints", 1, hints)

    # ---- screens ----

    def _base_screen(self):
        if self.pd.status == "paused":
            return self._controls_screen()
        if self._job_active():
            screen = Screen("view", "printing", "print")
        else:
            screen = Screen("home", "main", "home")
        return screen

    def _controls_screen(self):
        screen = Screen("print", "printing", "print")
        screen.sel = 1
        return screen

    def _controls(self):
        if self._job_active():
            self.show(self._controls_screen())
        else:
            self.Goto_MainMenu()

    def Goto_MainMenu(self):
        self.checkkey = self.MainMenu
        if self.save_z is not None and not self._job_active():
            offset, self.save_z = self.save_z, None
            self._ask_save_z(offset)
            return
        self.show(self._base_screen())

    def Goto_PrintProcess(self):
        self.Goto_MainMenu()

    def _home_at(self, sel):
        self.Goto_MainMenu()
        if self.screen.kind == "home":
            self.screen.sel = sel

    def _back(self, sel):
        return Row("back", "back", action=lambda: self._home_at(sel))

    def _temp_value(self, name):
        if name == "nozzle":
            data = self.pd.thermalManager["temp_hotend"][0]
            limit = self._heater_max("extruder", 15, self.pd.MAX_E_TEMP)
            command = "M104 S%d"
        else:
            data = self.pd.thermalManager["temp_bed"]
            limit = self._heater_max("heater_bed", 10, self.pd.BED_MAX_TARGET)
            command = "M140 S%d"
        return Value(lambda: data["target"], lambda v: self._run(command % v),
                     1, 10, 0, limit)

    def _z_value(self):
        def apply(v):
            self.z_target = v
            if not self.z_busy:
                self._apply_z()
        return Value(lambda: self._status("gcode_move")["homing_origin"][2],
                     apply, 0.01, 0.02, -5., 5., "%.2f", live=True)

    def _apply_z(self):
        target = self.z_target
        self.z_busy = True

        if self.save_z is not None:
            self.save_z = target

        def done():
            self.z_busy = False
            if self.z_target != target:
                self._apply_z()
        move = 1 if self._homed() else 0
        self._run("SET_GCODE_OFFSET Z=%.3f MOVE=%d" % (target, move), done)

    def _cooldown(self):
        self._run("TURN_OFF_HEATERS")

    def _preheat(self, temps):
        self._run("M104 S%d\nM140 S%d" % tuple(temps))

    def _menu_preheat(self):
        rows = [self._back(1)]
        for name, temps in self.presets:
            rows.append(Row("preheat", name, note="%d/%d" % tuple(temps),
                            action=lambda t=temps: self._preheat(t)))
        rows.append(Row("cool", "cool", action=self._cooldown))
        self.show(Screen("menu", "preheat", "preheat", rows))

    def _menu_control(self, sel=0):
        screen = Screen("menu", "control", "move", [
            self._back(3),
            Row("move", "axis", more=True, action=self._menu_move),
            Row("nozzle", "heat", more=True, action=self._menu_heat),
            Row("home", "home", action=self._home_axes),
            Row("mesh", "level", action=self._measure_bed),
            Row("motor", "motor", action=lambda: self._run("M84")),
            Row("macro", "macros", more=True, action=self._menu_macros)])
        screen.sel = sel
        self.show(screen)

    def _menu_heat(self):
        self.show(Screen("menu", "heat", "nozzle", [
            Row("back", "back", action=lambda: self._menu_control(2)),
            Row("nozzle", "nozzle", value=self._temp_value("nozzle")),
            Row("bed", "bed", value=self._temp_value("bed")),
            Row("fan", "fan", value=self._fan_value()),
            Row("cool", "cool", action=self._cooldown)]))

    def _fan_value(self):
        return Value(lambda: round(self._status("fan").get("speed", 0) * 100),
                     lambda v: self._run("M106 S%d" % round(v * 2.55)),
                     1, 10, 0, 100, "%d%%")

    def _home_axes(self):
        origin = self.screen

        def done():
            self.homing = False
            if self.screen.title == "wait":
                self.show(origin)
        self.homing = True
        self.show(Screen("menu", "wait", "home", lines=["Homing all axes..."]))
        self._run("G28", done)

    def _axis_value(self, axis):
        index = "xyz".index(axis)
        toolhead = self._status("toolhead")

        def apply(v):
            if not self._homed():
                self.show_popup("Home the printer first (Auto home).")
                return
            self._run("SAVE_GCODE_STATE NAME=_e3v3se_ui\nG90\nG1 %s%.2f F%d\n"
                      "RESTORE_GCODE_STATE NAME=_e3v3se_ui"
                      % (axis.upper(), v, 600 if axis == "z" else 5000))
        step, fast = (0.1, 1.) if axis == "z" else (1., 10.)
        low = max(0., toolhead["axis_minimum"][index])
        return Value(lambda: self._status("gcode_move")["gcode_position"][index],
                     apply, step, fast, low, toolhead["axis_maximum"][index],
                     "%.1f")

    def _extrude(self, v):
        if not v:
            return
        if not self._status("extruder").get("can_extrude"):
            self.show_popup("Nozzle is too cold. Preheat it first.")
            return
        self._run("SAVE_GCODE_STATE NAME=_e3v3se_ui\nM83\nG1 E%d F300\n"
                  "RESTORE_GCODE_STATE NAME=_e3v3se_ui" % v)

    def _menu_move(self):
        rows = [Row("back", "back", action=lambda: self._menu_control(1)),
                Row("home", "home", action=self._home_axes)]
        for axis, icon in (("x", "x"), ("y", "y"), ("z", "zaxis")):
            rows.append(Row(icon, "m" + axis, value=self._axis_value(axis)))
        rows += [Row("e", "me", value=Value(lambda: 0, self._extrude, 1, 5,
                                            -50, 50, "%dmm")),
                 Row("motor", "motor", action=lambda: self._run("M84"))]
        self.show(Screen("menu", "move", "move", rows))

    def _menu_macros(self):
        rows = [Row("back", "back", action=lambda: self._menu_control(6))]
        for macro in self.custom_macros:
            rows.append(Row("macro", text=macro["label"],
                            action=lambda m=macro: self._run(m["gcode"])))
        self.show(Screen("menu", "macros", "macro", rows))
        if not self.custom_macros:
            self.screen.first_row = 6
            self.screen.lines = ["No macros yet.", "", "Add sections named",
                                 "[e3v3se_display MACRO1]", "to printer.cfg."]

    def _menu_settings(self):
        self.show(Screen("menu", "settings", "settings", [
            self._back(4),
            Row("z", "zoff", value=self._z_value()),
            Row("save", "savez", action=self._save_z),
            Row("spool", "spool", more=True,
                action=lambda: self._menu_spools(self._menu_settings)),
            Row("stop", "restart", more=True, action=self._ask_restart)]))

    def _menu_info(self):
        self.show(Screen("menu", "info", "info", [
            self._back(5),
            Row("graph", "graph", more=True, action=self._show_graph),
            Row("mesh", "mesh", more=True, action=self._show_mesh),
            Row("stats", "stats", more=True, action=self._show_stats),
            Row("nozzle", "sensors", more=True, action=self._show_sensors),
            Row("info", "system", more=True, action=self._show_system)]))

    def _show_sensors(self):
        """Live values, also those of [temperature_sensor] sections."""
        def tick():
            lines = []
            for step, name, source in (("nozzle", "Nozzle", "extruder"),
                                       ("bed", "Bed", "heater_bed")):
                power = self._status(source).get("power") or 0.
                lines.append("%-14s%4d C %4d%%" % (
                    name, self._heaters()[step][0], round(100 * power)))
            for name, sensor in self.printer.lookup_objects("temperature_sensor"):
                value = sensor.get_status(self._now()).get("temperature")
                if value is not None:
                    lines.append("%-14s%4d C" % (
                        name.split(None, 1)[-1].replace("_", " ")[:14], value))
            load = self._status("system_stats").get("sysload")
            if load is not None:
                lines.append("%-14s%6.2f" % ("Pi load", load))
            screen.lines = lines[:7 if self.H > 240 else 5]
        screen = Screen("menu", "sensors", "nozzle", [
            Row("back", "back", action=self._menu_info)], first_row=7)
        screen.tick = tick
        tick()
        self.show(screen)

    def _ask_restart(self):
        if self._job_active():
            self.show_popup("Not possible during a print.")
            return

        def restart():
            self.show(Screen("menu", "wait", "info", lines=["Restarting..."]))
            self._run("FIRMWARE_RESTART")
        self.show(Screen("menu", "restart", "stop", [
            Row("back", "back", action=self._menu_settings),
            Row("stop", text="Restart now", action=restart)],
            ["Restart Klipper?", "", "Changes that are not saved,",
             "like the Z offset, are lost."], first_row=6))

    def _info_page(self, title, icon, lines):
        screen = Screen("menu", title, icon, [
            Row("back", "back", action=self._menu_info)], lines, first_row=7)
        self.show(screen)
        return screen

    def _show_graph(self):
        screen = Screen("graph", "graph", "graph",
                        [Row("back", "back", action=self._menu_info)])
        self.show(screen)

    def _show_mesh(self):
        self.show(Screen("mesh", "mesh", "mesh", [
            Row("mesh", action=self._measure_bed),
            Row("back", action=self._menu_info)]))
        self.screen.sel = 1

    def _measure_bed(self):
        waiting = Screen("menu", "wait", "mesh", lines=[
            "Measuring the bed...", "", "This takes a few minutes."])
        self.show(waiting)

        def done():
            if self.screen is waiting:
                if self._status("configfile").get("save_config_pending"):
                    self._ask_save(["Save the new bed mesh?", "",
                                    "Klipper restarts to save it."],
                                   "SAVE_CONFIG", self._show_mesh)
                else:
                    self._show_mesh()
        home = "" if self._homed() else "G28\n"
        self._run(home + "BED_MESH_CALIBRATE", done)

    def _show_stats(self):
        screen = self._info_page("stats", "stats", ["Loading..."])

        def done(totals):
            if self.screen is not screen:
                return
            if not totals:
                self._info_page("stats", "stats", ["No statistics available."])
                return
            hours = totals.get("total_print_time", 0) / 3600.
            longest = totals.get("longest_print", 0) / 3600.
            meters = totals.get("total_filament_used", 0) / 1000.
            self._info_page("stats", "stats", [
                "Prints", "  %d" % totals.get("total_jobs", 0), "",
                "Print time", "  %.1f hours" % hours, "",
                "Longest print", "  %.1f hours" % longest, "",
                "Filament used", "  %.1f m" % meters])
        self._background(lambda: self._fetch(
            "/server/history/totals")["job_totals"], done)

    def _show_system(self):
        self.pd.get_additional_values()
        version = str(self.printer.get_start_args().get("software_version", "?"))
        address, wifi = network_info()
        self._info_page("system", "info", [
            "Creality Ender-3 V3 SE", "  Bed " + self.pd.MACHINE_SIZE, "",
            "Klipper", "  " + version[:26], "",
            "Network", "  " + socket.gethostname()[:26], "  " + address, "",
            "Wi-Fi", "  " + wifi])

    # ---- filament ----

    def _menu_filament(self, back=None):
        back = back or (lambda: self._home_at(2))
        self.show(Screen("menu", "filament", "load", [
            Row("back", "back", action=back),
            Row("load", "load", action=lambda: self._filament_heat("load", back)),
            Row("unload", "unload",
                action=lambda: self._filament_heat("unload", back)),
            Row("nozzle", "purge", note="10mm", action=lambda: self._extrude(10)),
            Row("spool", "spool", more=True, action=lambda: self._menu_spools(
                lambda: self._menu_filament(back)))]))

    def _filament_heat(self, mode, back, temp=None):
        def again():
            self._menu_filament(back)
        hot = self.pd.thermalManager["temp_hotend"][0]
        if temp is None and hot["target"] < self.pd.EXTRUDE_MINTEMP:
            rows = [Row("back", "back", action=again)]
            for name, temps in self.presets:
                rows.append(Row("preheat", name, note="%d" % temps[0],
                                action=lambda t=temps[0]:
                                self._filament_heat(mode, back, t)))
            self.show(Screen("menu", "filament", "load", rows))
            return

        def cancel():
            self._filament_cool()
            again()
        goal = temp or hot["target"]
        if temp is not None:
            self.filament_heat = True
            self._run("M104 S%d" % temp)
        screen = Screen("menu", "filament", "load",
                        [Row("back", "cancel", action=cancel)], first_row=7)

        def tick():
            screen.lines = ["Heating the nozzle...", "",
                            "  %d / %d" % (hot["celsius"], goal)]
            if hot["celsius"] >= goal - 3 and hot["target"] >= goal - 3:
                if mode == "load":
                    self._filament_insert(back, cancel)
                else:
                    self._filament_move("unload", back)
        screen.tick = tick
        self.show(screen)
        tick()

    def _filament_cool(self):
        """Only switch the heater off if this menu switched it on."""
        if self.filament_heat and not self._job_active():
            self._run("M104 S0")
        self.filament_heat = False

    def _filament_insert(self, back, cancel):
        self.show(Screen("menu", "filament", "load", [
            Row("load", "continue", action=lambda: self._filament_move("load", back)),
            Row("back", "cancel", action=cancel)],
            ["Push the filament in until", "it stops, then continue."], first_row=6))

    def _filament_move(self, mode, back):
        def split(length, speed):
            moves = []
            while abs(length) > .01:
                part = max(-25., min(25., length))
                moves.append("G1 E%.2f F%d" % (part, speed))
                length -= part
            return moves
        if mode == "load":
            text, moves = "Loading...", split(self.load_length, 300)
        elif mode == "more":
            text, moves = "Loading...", split(20., 300)
        else:
            text = "Unloading..."
            moves = split(10., 300) + split(-self.unload_length - 10., 1500)
        waiting = Screen("menu", "wait", "load", lines=[text])
        self.show(waiting)

        def finish():
            self._filament_cool()
            back()

        def done():
            if self.screen is not waiting:
                return
            if mode == "unload":
                rows = [Row("load", "load",
                            action=lambda: self._filament_heat("load", back)),
                        Row("ok", "done", action=finish)]
                lines = ["Pull the filament out."]
            else:
                rows = [Row("ok", "done", action=finish),
                        Row("load", "more",
                            action=lambda: self._filament_move("more", back))]
                lines = ["Is the new color coming out", "clean?"]
            self.show(Screen("menu", "filament", "load", rows, lines, first_row=6))
        self._run("\n".join(["SAVE_GCODE_STATE NAME=_e3v3se_ui", "M83"] + moves + [
            "RESTORE_GCODE_STATE NAME=_e3v3se_ui", "M400"]), done)

    # ---- spools ----

    def _menu_spools(self, back):
        screen = Screen("menu", "spool", "spool", [
            Row("back", "back", action=back)], ["Loading spools..."],
            first_row=7)
        self.show(screen)

        def choose(spool_id):
            def done(result):
                self.spool_due = 0.
                self.spool = None
                self._poll_spool()
                back()
            self._background(lambda: self._fetch(
                "/server/spoolman/spool_id", {"spool_id": spool_id}), done)

        def loaded(spools):
            if self.screen is not screen:
                return
            if not spools:
                screen.lines = ["No spools found."]
                self.show(screen)
                return
            active = self.spool["id"] if self.spool else None
            spools.sort(key=lambda s: (s["id"] != active, -s["id"]))
            rows = [Row("back", "back", action=back)]
            for spool in spools:
                filament = spool.get("filament") or {}
                name = " ".join(t for t in (filament.get("material"),
                                            filament.get("name")) if t)
                left = spool.get("remaining_weight")
                color = parse_color(filament.get("color_hex"))
                rows.append(Row(
                    "ok" if spool["id"] == active else "spool", text=name,
                    note="" if left is None else "%dg" % left,
                    swatch=None if color is None or spool["id"] == active
                    else rgb(*color), action=lambda n=spool["id"]: choose(n)))
            self.show(Screen("menu", "spool", "spool", rows))
        self._background(lambda: self._fetch("/server/spoolman/proxy", {
            "request_method": "GET", "path": "/v1/spool"}), loaded)

    # ---- saving ----

    def _ask_save(self, lines, script, back):
        def save():
            self.show(Screen("menu", "wait", "save", lines=[
                "Saving...", "", "Klipper will restart."]))
            self._run(script)
        self.show(Screen("menu", "save", "save", [
            Row("back", "later", action=back),
            Row("save", "savenow", action=save)], lines, first_row=6))

    def _save_z(self):
        offset = self._status("gcode_move")["homing_origin"][2]
        if self._job_active():
            self.save_z = offset
            self.show_popup("You will be asked to save the Z offset when the "
                            "print is finished.")
        else:
            self._ask_save_z(offset)

    def _ask_save_z(self, offset):
        if abs(offset) < 0.0005:
            self.show_popup("Nothing to save: the Z offset is not changed.")
            return
        commands = self.gcode.ready_gcode_handlers
        apply = "Z_OFFSET_APPLY_PROBE"
        if apply not in commands and "Z_OFFSET_APPLY_ENDSTOP" in commands:
            apply = "Z_OFFSET_APPLY_ENDSTOP"
        self._ask_save(["Save this Z offset change?", "", "  %+.3f mm" % offset, "",
                        "Klipper restarts to save it."],
                       "SET_GCODE_OFFSET Z=%.3f\n%s\nSAVE_CONFIG" % (offset, apply),
                       self.Goto_MainMenu)

    # ---- pausing at a layer ----

    def _pauses(self, path):
        """Layers (counted from 0) at which this file will pause."""
        if self.gate is None or path is None:
            return {}
        root = self.gate.card.sdcard_dirname
        if self.gate.path != os.path.join(root, path):
            return {}
        return self.gate.targets

    def _toggle_pause(self, path, layer):
        movie = self.movie[1]
        if self.gate is None:
            card = self.printer.lookup_object("virtual_sdcard")
            self.gate = PauseGate(card, self._paused_by_gate)
        full = os.path.join(self.gate.card.sdcard_dirname, path)
        if self.gate.path != full:
            self.gate.path, self.gate.targets = full, {}
        if layer in self.gate.targets:
            del self.gate.targets[layer]
        else:
            self.gate.targets[layer] = movie.layers[layer]

    def _paused_by_gate(self, layer):
        self.paused_at = layer

    def _pick_layer(self):
        """Choose a layer of the running print."""
        path, movie = self.pd.file_name, self.movie[1]
        if self.movie[0] != path or not movie:
            self.show_popup("The layers of this file are not available.")
            return
        now = movie.find(self._status("virtual_sdcard").get("file_position", 0))[0]
        if now + 2 >= len(movie.layers):
            self.show_popup("The print is almost finished.")
            return
        screen = Screen("pick", "tune", "print")
        screen.path, screen.first = path, now + 1
        screen.scrub = now + 1
        self.show(screen)

    def _draw_pick(self, s):
        self._draw_stage(s, s.path, False)
        total, pauses = len(self.movie[1].layers), self._pauses(s.path)
        back = s.scrub == s.first
        chosen = s.scrub in pauses
        self._draw_bar(100 * (s.scrub + 1) // total, s.path)
        self._pick_block(
            "Back" if back else "Layer %d" % (s.scrub + 1), "of %d" % total,
            "Turn to choose a layer" if back else
            "Click: remove the pause" if chosen else "Click: pause before it",
            "%d planned" % len(pauses) if pauses else "")

    def _pick_block(self, title, count, hint, note):
        self._block_row(title, count, ORANGE)
        self._put(("block", "hint"), hint, lambda: self._centered(268, hint, WHITE))
        self._put(("block", "note"), note, lambda: self._centered(292, note))

    def _layer_menu(self, s):
        """What to do with the layer found on the start screen."""
        layer, planned = s.scrub, s.scrub in self._pauses(s.path)

        def resume(scrub):
            s.scrub = scrub
            self.show(s)

        def toggle():
            self._toggle_pause(s.path, layer)
            resume(None)
        rows = [Row("back", "back", action=lambda: resume(layer))]
        if layer > 0:
            rows.append(Row("print", text="Remove this pause" if planned else
                            "Pause before layer %d" % (layer + 1), action=toggle))
        rows.append(Row("ok", "done", action=lambda: resume(None)))
        self.show(Screen("menu", "start", "print", rows))

    # ---- skipping parts ----

    def _parts(self):
        return [o["name"] for o in self._status("exclude_object").get("objects", [])]

    def _menu_skip(self):
        parts, movie = self._parts(), self.movie[1]
        known = movie and movie.owners and all(p in movie.names for p in parts)
        if known:
            screen = Screen("skip", "skip", "skip")
            screen.parts = parts
            self.show(screen)
            return
        rows = [Row("back", "back", action=self._menu_tune)]
        for part in parts:
            rows.append(Row("skip", text=part_name(part),
                            action=lambda p=part: self._confirm_skip(p)))
        self.show(Screen("menu", "skip", "skip", rows))

    def _confirm_skip(self, part):
        if part in self._status("exclude_object").get("excluded_objects", []):
            return

        def skip():
            self._run("EXCLUDE_OBJECT NAME=%s" % part)
            self._controls()
        self.show(Screen("menu", "skip", "skip", [
            Row("back", "back", action=self._menu_skip),
            Row("skip", "skip", action=skip)],
            textwrap.wrap(part_name(part), self.COLS)[:3] + [
                "", "Stop printing this part?", "This cannot be undone."],
            first_row=6))

    def _menu_tune(self):
        def factor(name, command):
            return Value(lambda: round(self._status("gcode_move")[name] * 100),
                         lambda v: self._run(command % v), 1, 10, 10, 300, "%d%%")
        rows = [Row("back", "back", action=self._controls)]
        if self.pd.status == "paused":
            rows.append(Row("load", "filament", more=True, action=lambda: (
                self._menu_filament(self._menu_tune))))
        if len(self._parts()) > 1:
            rows.append(Row("skip", "skip", more=True, action=self._menu_skip))
        rows += [
            Row("speed", "speed", value=factor("speed_factor", "M220 S%d")),
            Row("nozzle", "nozzle", value=self._temp_value("nozzle")),
            Row("bed", "bed", value=self._temp_value("bed")),
            Row("fan", "fan", value=self._fan_value()),
            Row("z", "zoff", value=self._z_value()),
            Row("save", "savez", action=self._save_z),
            Row("flow", "flow", value=factor("extrude_factor", "M221 S%d"))]
        if "pressure_advance" in self._status("extruder"):
            rows.append(Row("e", text="Pressure adv.", value=Value(
                lambda: self._status("extruder")["pressure_advance"],
                lambda v: self._run("SET_PRESSURE_ADVANCE ADVANCE=%.3f" % v),
                .001, .01, 0., 1., "%.3f")))
        if self.movie[1] and self.movie[0] == self.pd.file_name:
            rows.append(Row("print", text="Pause at a layer", more=True,
                            action=self._pick_layer))
        self.show(Screen("menu", "tune", "tune", rows))

    def _menu_files(self, subdir=""):
        self.subdir = subdir
        card = self.printer.lookup_object("virtual_sdcard", None)
        files = [f[0] for f in card.get_file_list(True)] if card else []
        folders, names = set(), []
        for path in files:
            if path.startswith(subdir):
                name, sep, rest = path[len(subdir):].partition("/")
                if sep:
                    folders.add(name)
                else:
                    names.append(name)
        if subdir:
            parent = subdir.rstrip("/").rpartition("/")[0]
            parent = parent + "/" if parent else ""
            rows = [Row("back", "back", action=lambda: self._menu_files(parent))]
        else:
            rows = [self._back(0)]
        for name in sorted(folders, key=str.lower):
            rows.append(Row("folder", text=name, more=True,
                            action=lambda n=name: self._menu_files(subdir + n + "/")))
        root = card.sdcard_dirname if card else ""

        def age(name):
            try:
                return -os.path.getmtime(os.path.join(root, subdir + name))
            except OSError:
                return 0
        for name in sorted(names, key=lambda n: (age(n), n.lower())):
            rows.append(Row("print", text=os.path.splitext(name)[0],
                            action=lambda n=name: self._menu_start(subdir + n)))
        self.show(Screen("menu", "files", "folder", rows))
        if not files:
            self.screen.first_row = 6
            self.screen.lines = ["No files found."]

    def _menu_start(self, path):
        def start():
            self._run('SDCARD_PRINT_FILE FILENAME="%s"' % path)
            self.show(self._starting(path))
        screen = Screen("start", "start", "print", [
            Row("print", "start", action=start),
            Row("back", "back", action=lambda: self._menu_files(self.subdir))])
        self._movie(path)
        screen.path, screen.info = path, self._file_info(path)
        self.show(screen)

    def _starting(self, path):
        return Screen("menu", "wait", "print", lines=["Starting print..."])

    def _file_info(self, path):
        try:
            root = self.printer.lookup_object("virtual_sdcard").sdcard_dirname
            with open(os.path.join(root, path), "rb") as f:
                text = f.read(65536)
                size = f.seek(0, os.SEEK_END)
                f.seek(max(0, size - 65536))
                text = (text + b"\n" + f.read()).decode("utf-8", "ignore")
        except Exception:
            return {}
        info = {}
        match = re.search(r"estimated printing time \(normal mode\) *= *([^\n]+)", text)
        if not match:
            match = re.search(r"total estimated time: *([^\n;]+)", text)
        if match:
            info["time"] = short_time(match.group(1))
            info["seconds"] = seconds(match.group(1))
        else:
            match = re.search(r"^;TIME:(\d+)", text, re.M)
            if match:
                info["time"] = hhmm(int(match.group(1)))
                info["seconds"] = int(match.group(1))
        match = re.search(r"^; *filament_type *= *([^\s;,]+)", text, re.M)
        if match:
            info["type"] = match.group(1).strip('"')[:5]
        match = re.search(r"filament used \[g\] *= *([\d.]+)", text)
        if match:
            info["grams"] = float(match.group(1))
        match = re.search(r"^; *layer_height *= *([\d.]+)", text, re.M | re.I)
        if not match:
            match = re.search(r"^;Layer height: *([\d.]+)", text, re.M)
        if match:
            info["layer"] = match.group(1) + " mm"
        return info

    def _menu_stop(self):
        def stop():
            self._run("CANCEL_PRINT")
            self.show(Screen("menu", "wait", "stop", lines=["Stopping print..."]))
        self.show(Screen("menu", "stop", "stop", [
            Row("back", "keep", action=self.Goto_MainMenu),
            Row("stop", "stop", action=stop)],
            ["The print will be cancelled.", "This cannot be undone."],
            first_row=6))

    def show_popup(self, message=""):
        if not message:
            return
        previous = self.screen
        if previous.title == "message":
            previous = previous.previous

        def close():
            if previous.title == "wait" and not self.homing:
                self.Goto_MainMenu()
            else:
                previous.edit = None
                self.show(previous)
        lines = []
        for part in ascii_text(message).split("\n"):
            lines += textwrap.wrap(part, self.COLS)
        screen = Screen("menu", "message", "info", [Row("ok", "ok", action=close)],
                        lines[:12], first_row=7)
        screen.previous = previous
        self._wake()
        self.show(screen)

    def _wake(self):
        self.last_input = self._now()
        if self.is_dimmed:
            self.lcd.set_backlight_brightness(40)
            self.is_dimmed = False

    def cmd_M117(self, gcmd):
        self.message = gcmd.get_raw_command_parameters() or None
        self.refresh()

    def cmd_LINK_TEST(self, gcmd):
        """Repaint a plain picture many times; every error leaves a mark."""
        if self._job_active():
            raise gcmd.error("Not while printing")
        self._wake()
        self._link_test(False)

    def _link_test(self, slow):
        name = "Slow test" if slow else "Fast test"
        screen = Screen("link", "wait", "info")
        screen.sel = int(slow)
        self.show(screen)
        self.lcd.dirty = False
        self.lcd.pace = 0.009 if slow else 0.003
        self.lcd.plain = True
        self._centered(8, name + " running...", WHITE)
        half, end = self.H // 2, self.H - 40
        self.lcd.draw_rectangle(1, ORANGE, 0, 32, 239, half - 1)
        dice = random.Random(1)
        for n in range(4000):
            color, top, bottom = (
                (ORANGE, 32, half - 1), (BLACK, half, end - 1))[n % 2]
            x, y = dice.randrange(230), dice.randrange(top, bottom - 9)
            self.lcd.art.append((color, (x, y, x + dice.randrange(1, 10),
                                         y + dice.randrange(1, 10))))
        self.lcd.kick()

        def tick():
            if not self.lcd.art:
                screen.tick = None
                self.lcd.pace = 0.003
                self._centered(8, name + " done", WHITE)
                self._centered(end + 8, "Any marks above or below?", WHITE)
                self._centered(end + 24,
                               "Click: back" if slow else "Click: slow test")
        screen.tick = tick

    def cmd_COMMAND_TEST(self, gcmd):
        """Try commands that are only known from the display's own program."""
        if self.W != 240:
            raise gcmd.error("Only for the upright layout")
        if self._job_active():
            raise gcmd.error("Not while printing")
        self._wake()
        self.show(Screen("commands", "wait", "info"))
        self.lcd.dirty = False
        lcd = self.lcd
        # A title bar on purpose: orange only if the rule has been switched off
        lcd.plain = True
        lcd.draw_rectangle(1, ORANGE, 0, 0, 239, 19)
        self._text(8, 24, "0 Bar: blue or orange?", GREY)
        self._text(8, 48, "1 Only the pause button:", GREY)
        lib, pic = IMAGES["r_print"]
        source = {0: 1, 2: 182, 4: 382, 6: 582, 9: 782, 12: 982, 15: 1182,
                  17: 1382, 27: 2382}[lib] + pic
        lcd.raw(0x71, source, 72, 0, 135, 63, 16, 66)
        lcd.raw(0x71, source, 88, 16, 119, 47, 101, 81)
        self._text(8, 140, "2 One line up and down:", GREY)
        lcd.set_palette(WHITE, ORANGE)
        points = []
        for n in range(10):
            points += [12 + 24 * n, 192 if n % 2 else 162]
        lcd.raw(0x56, *points)
        self._centered(300, "Click: back")

    def _label(self, x, y, text, font="text", color=WHITE, background=BLACK):
        self.lcd.draw_string(True, FONTS[font][0], color, background, x, y,
                             ui_text(text))

    def cmd_FONT_TEST(self, gcmd):
        """Are letters of different width drawn next to each other?"""
        if self._job_active():
            raise gcmd.error("Not while printing")
        self._wake()
        self.show(Screen("commands", "wait", "info"))
        self.lcd.dirty = False
        self._text(8, 6, "Old: loading-bar 47min", GREY)
        y = 30
        for font, text in (("title", "Ender-3 V3 SE"),
                           ("text", "loading-bar-fidget, 47 min"),
                           ("small", "Ends 21:19, layer 30/76, 215\u00b0"),
                           ("large", "Filament")):
            height, width = FONTS[font][1], text_width(text, font)
            self._label(8, y, text, font, GREY if font == "small" else WHITE)
            # The line belongs right behind the last letter
            self.lcd.draw_rectangle(1, ORANGE, 8 + width, y, 9 + width,
                                    y + height - 1)
            y += height + 4
        self.lcd.draw_rectangle(1, ORANGE, 8, y, 231, y + 29)
        self._label(18, y + 4, "Speed", "text", BLACK, ORANGE)
        self._label(222 - text_width("115%", "text"), y + 4, "115%", "text",
                    BLACK, ORANGE)
        y += 34
        self._label(8, y, "67", "huge")
        x = 8 + text_width("67", "huge")
        self._label(x + 3, y + 2, "%", "title", GREY)
        self.lcd.draw_rectangle(1, ORANGE, x, y, x + 1, y + 47)
        self._label(130, y + 14, "Click: back", "small", GREY)

    def cmd_SPEED_TEST(self, gcmd):
        """Fill an area with 3000 small squares, first normally, then fast."""
        if self.W != 240:
            raise gcmd.error("Only for the upright layout")
        if self._job_active():
            raise gcmd.error("Not while printing")
        self._wake()
        screen = Screen("speed", "wait", "info")
        self.show(screen)
        self.lcd.dirty = False
        squares = [(x, y, x + 3, y + 3) for y in range(48, 248, 4)
                   for x in range(0, 240, 4)]
        random.Random(1).shuffle(squares)
        times, begun = [], [self._now()]
        self.lcd.plain = True
        self._centered(8, "1 Normal...", WHITE)
        self.lcd.art.extend((ORANGE, square) for square in squares)
        self.lcd.kick()

        def tick():
            if self.lcd.running or self.screen is not screen:
                return
            times.append(self.lcd.idle_since - begun[0])
            if len(times) == 1:
                self.lcd.draw_rectangle(1, BLACK, 0, 48, 239, 247)
                self._centered(8, "2 Fast...", WHITE)
                self.lcd.fast_fill(ORANGE, squares)
                begun[0] = self._now()
                return
            screen.tick = None
            self._centered(8, "Done", WHITE)
            self._centered(256, "Normal %.1f s, fast %.1f s" % tuple(times))
            self._centered(276, "Any black squares left?", WHITE)
            self._centered(300, "Click: back")
        screen.tick = tick

    def cmd_ROTATE_TEST(self, gcmd):
        if self.W != 240:
            raise gcmd.error("Only for the upright layout")
        if self._job_active():
            raise gcmd.error("Not available while printing")
        direction = gcmd.get_int("DIR", 1, minval=0, maxval=3)
        self.show(Screen("rotate", "message", "info"))
        for value in (0x34, 0x5A, 0xA5, direction):
            self.lcd.byte(value)
        self.lcd.send()
        self.lcd.draw_rectangle(1, BLACK, 0, 0, 239, 239)
        self.lcd.draw_rectangle(0, ORANGE, 4, 4, 235, 235)
        self.lcd.draw_rectangle(1, ORANGE, 4, 4, 30, 30)
        self._text(40, 40, "Rotation test DIR=%d" % direction)
        self._image("t_main", 40, 80)
        self._image("i_home", 40, 120)
        if not direction:
            self.Goto_MainMenu()

    def _draw_rotate(self, s):
        pass

    # ---- manual probe (step logic comes from the original module) ----

    def Goto_ManualProbe_Menu(self):
        self.checkkey = self.ManualProbeProcess
        self.show(Screen("probe", "probe", "z"))

    def Draw_Manual_Probe_Menu(self, draw_static_elements=False, draw_error=False):
        self.refresh()

    # ---- input ----

    def key_event(self, key, eventtime):
        self.marquee = 0
        asleep = self.is_dimmed
        self._wake()
        if self.wipe:
            self.wipe[0] = -1e9  # the user is faster than the animation
        try:
            if asleep:
                if self.screen.kind == "saver":
                    self.Goto_MainMenu()
                return
            if self.checkkey in (self.ManualProbeProcess, self.IconFinder):
                super().key_event(key, eventtime)
            elif key == "click":
                self._click()
            elif key in ("up", "fast_up"):
                self._turn(-1, key == "fast_up")
            elif key in ("down", "fast_down"):
                self._turn(1, key == "fast_down")
        except self.printer.command_error as e:
            self.show_popup(str(e))
        except Exception:
            logging.exception("e3v3se_ui: input failed")

    def _turn(self, direction, fast):
        s = self.screen
        if s.kind == "view":
            page = max(0, min(PAGES - 1, s.page + direction))
            if page != s.page:
                self._set_page(page)
            return
        if s.kind == "done":
            self._switch("again")
            return
        if s.kind == "graph":
            return
        if s.scrub is not None:
            last = len(self.movie[1].layers) - 1
            low = s.first if s.kind == "pick" else 0
            s.scrub = max(low, min(last, s.scrub + direction * (10 if fast else 1)))
            self.refresh()
            return
        if s.edit is not None:
            value = s.rows[s.sel].value
            step = value.fast if fast else value.step
            s.edit = min(value.high, max(value.low, s.edit + direction * step))
            if value.live:
                value.apply(s.edit)
        else:
            count = {"home": 6, "print": 3, "again": 2}.get(s.kind, len(s.rows))
            if s.kind == "skip":
                count = len(s.parts) + 1
            elif s.kind == "start" and self.movie[0] == s.path and self.movie[1]:
                count = 3
            s.sel = max(0, min(count - 1, s.sel + direction))
        self.refresh()

    def _click(self):
        s = self.screen
        if s.kind == "home":
            (self._menu_files, self._menu_preheat, self._menu_filament,
             self._menu_control, self._menu_settings, self._menu_info)[s.sel]()
        elif s.kind == "view":
            self._switch("print")
        elif s.kind == "done":
            self._switch("again")
        elif s.kind == "again":
            if s.sel == 0:
                self._menu_start(s.path)
            else:
                self.Goto_MainMenu()
        elif s.kind == "start" and s.sel == 2:
            if s.scrub is None:
                s.scrub = len(self.movie[1].layers) // 2
            else:
                self._layer_menu(s)
        elif s.kind == "pick":
            if s.scrub != s.first:
                self._toggle_pause(s.path, s.scrub)
            self._controls()
        elif s.kind == "skip":
            if s.sel < len(s.parts):
                self._confirm_skip(s.parts[s.sel])
            else:
                self._menu_tune()
        elif s.kind == "print":
            if s.sel == 0:
                self._menu_tune()
            elif s.sel == 1:
                self._run("RESUME" if self.pd.status == "paused" else "PAUSE")
            else:
                self._menu_stop()
        elif s.kind == "speed":
            self.lcd.clear()
            self.Goto_MainMenu()
            return
        elif s.kind == "commands":
            self.Goto_MainMenu()
            return
        elif s.kind == "link":
            self.lcd.pace = 0.003
            if s.tick is not None or s.sel:
                self.Goto_MainMenu()
            else:
                self._link_test(True)
            return
        elif s.kind == "rotate":
            for value in (0x34, 0x5A, 0xA5, 0):
                self.lcd.byte(value)
            frame = bytes(self.lcd.data_frame)
            self.lcd.data_frame = self.lcd.data_frame_head
            self.Goto_MainMenu()
            self.lcd.queue.appendleft(frame)
            return
        elif s.rows:
            row = s.rows[s.sel]
            if s.edit is not None:
                result, s.edit = s.edit, None
                if not row.value.live:
                    row.value.apply(result)
            elif row.value is not None:
                s.edit = min(row.value.high, max(row.value.low, row.value.get()))
            elif row.action is not None:
                row.action()
        self.refresh()

    # ---- periodic update ----

    def EachMomentUpdate(self, eventtime):
        try:
            self._tick()
        except Exception:
            logging.exception("e3v3se_ui: update failed")
        return eventtime + self._update_interval

    def _tick(self):
        self.pd.update_variable()
        status, last = self.pd.status, self.last_status
        if not self.started:
            self.started = True
            self.last_status = status
            self.Goto_MainMenu()
        elif status != last:
            self.last_status = status
            self._wake()
            if status != "paused":
                self.paused_at = None
            if status in ("complete", "cancelled", "error") and self.gate:
                self.gate.targets = {}
            if status == "printing" and last != "paused":
                self.progress = 0
                self._begin_start()
                self.Goto_MainMenu()
            elif status == "paused" and self.screen.kind == "view":
                self._switch("print")
            elif status == "complete":
                self._show_done()
            elif status == "error":
                self.Goto_MainMenu()
                self.show_popup(self._status("print_stats").get("message")
                                or "Print failed.")
            elif status in ("cancelled", "standby"):
                self.Goto_MainMenu()
        if status not in ("printing", "paused"):
            self.start = None
        elif self.start is not None:
            self._watch_start()
        if self.is_manual_probe_active():
            if self.checkkey != self.ManualProbeProcess:
                self.Goto_ManualProbe_Menu()
        elif self.checkkey == self.ManualProbeProcess:
            self.Goto_MainMenu()
        if self.screen.kind == "print" and status == "printing" and (
                self._now() - self.last_input > CONTROLS_TIMEOUT):
            self._switch("view")
        self._poll_spool()
        self.ticks += 1
        self.marquee += 1
        if self.ticks % 4 == 1:
            self.history.append((
                self.pd.thermalManager["temp_hotend"][0]["celsius"],
                self.pd.thermalManager["temp_bed"]["celsius"]))
        if self.screen.tick is not None:
            self.screen.tick()
        idle = self._now() - self.last_input
        if (self.dim_after and idle >= self.dim_after and not self.is_dimmed
                and status != "printing" and self.checkkey == self.MainMenu
                and self.screen.title != "wait"):
            self.lcd.set_backlight_brightness(5)
            self.is_dimmed = True
            if self.screensaver and not self._job_active():
                self.show(Screen("saver", "main", "home"))
        if self.checkkey != self.IconFinder:
            self.refresh()

    def _show_done(self):
        """Wait a moment: commands got damaged right at the end of a print."""
        def ready(eventtime):
            if self.pd.status == "complete" and self.last_status == "complete":
                screen = Screen("done", "done", "ok")
                screen.path = self._status("print_stats").get("filename")
                self.show(screen)
        reactor = self.printer.get_reactor()
        reactor.register_callback(ready, reactor.monotonic() + SETTLE_TIME)


class WideUI(E3v3seUI):
    """The display turned by 90 degrees, with the knob on the right.

    Print screens show the model over the whole width. Below it are the bar,
    the name and three columns: a time, two lines that take turns, and the
    percentage.
    """
    W, H, COLS, ROWS = 320, 240, 38, 5
    TILE_X = (56, 128, 200)
    FOOTER_Y, PAGE_FOOTER_Y, FOOTER_X = 210, 204, (8, 110, 222)
    BAR_Y, BLOCK_Y, BED_Y = 152, 160, 38
    MODEL_X, BED_X, GRID_X, GRID_Y = 160, 56, (0, 112), 40
    CANVAS = (320, 152)
    VALUE_X = 216
    MESH_AT, MESH_AREA, MESH_SCALE_Y = (4, 52), (0, 51, 223, 197), 200
    PROBE_Y = (60, 92, 132)
    SAVER_Y = (56, 134, 150, 210)
    COLUMN, PERCENT_X = 112, 226
    LAYOUT, NAME_AT, HUNDRED_AT = "sideways", (8, 156, 190), (8, 38)

    def _is_full(self, s):
        return s.kind in STAGES and not s.page

    def _first_row(self, s):
        return max(0, self.ROWS - (8 - s.first_row)) if s.first_row else 0

    def _menu_lines(self, lines, first):
        """Less room for text: join headings with their values if needed."""
        room = (ROW_H * first - 6) // 18
        if first and len(lines) > room:
            short = []
            for line in lines:
                if short and line.startswith("  ") and (
                        len(short[-1]) + len(line) <= self.COLS):
                    short[-1] += line
                elif line:
                    short.append(line)
            lines = short[:room]
        return lines

    def _clear_block(self):
        for key in list(self.drawn):
            if isinstance(key, tuple) and key[0] in ("block", "digit"):
                del self.drawn[key]
        self.lcd.draw_rectangle(1, BLACK, 0, self.BLOCK_Y, self.W - 1, self.H - 1)

    def _set_page(self, page):
        self.screen.page = page
        self.canvas = None
        self.show(self.screen)

    def show(self, screen):
        """Keep a model that both screens show, only its colors change."""
        bed, old = self.drawn.get("bed"), self.screen
        if not (old is not screen and screen.kind != "done" and self._is_full(old)
                and self._is_full(screen) and bed and bed[0] == "movie"
                and bed[2] is self.movie[1] and self.canvas
                and self.canvas[0] is not None and not self.wipe
                and not self.lcd.art and not self.lcd.plain):
            super().show(screen)
            return
        self.screen = screen
        screen.created = self._now()
        self.lcd.clear()
        self.drawn = {key: self.drawn.get(key) for key in ("bed", "bar")}
        self.drain = screen.kind == "view"
        self._clear_block()
        self.lcd.redraw()

    def _starting(self, path):
        screen = Screen("begin", "wait", "print")
        screen.path = path
        return screen

    def _draw_begin(self, s):
        self._draw_stage(s, s.path, False)
        self._draw_bar(0, s.path)
        self._job_name(s.path)
        self._line("info", 8, 187, "Starting...", 13, ORANGE)

    # ---- parts of the block below the model ----

    def _line(self, key, x, y, text, width, color=GREY):
        text = ascii_text(text)[:width].ljust(width)
        self._put(("block", key), (text, color), lambda: self._text(x, y, text, color))

    def _big_percent(self, percent, x, y):
        self._put(("block", "percent"), percent, lambda: self.lcd.draw_icon(
            True, PERCENT_LIB, PERCENT_BASE + percent, x, y))

    def _buttons(self, labels, sel, y, x=8, width=96, down=False):
        for n, label in enumerate(labels):
            on = n == sel
            left, top = (x, y + 32 * n) if down else (x + (width + 8) * n, y)

            def draw(x=left, y=top, label=label, on=on):
                back = ORANGE if on else PANEL
                self.lcd.draw_rectangle(1, back, x, y, x + width - 1, y + 27)
                self._text(x + (width - 8 * len(label)) // 2, y + 6, label,
                           BLACK if on else WHITE, back)
            self._put(("block", "button", n), (label, on), draw)

    def _job_name(self, path):
        name = os.path.splitext(os.path.basename(path or ""))[0]
        name = ascii_text(without_time(name))
        self._line("name", 8, 163, name if len(name) < 39 else name[:36] + "..",
                   38, WHITE)

    def _columns(self, caption, digits, pairs, percent):
        """Time on the left, facts that take turns, percentage on the right."""
        self._put(("block", "caption"), caption, lambda: self._image(caption, 8, 185))
        self._digits(7, 205, digits.replace(" ", "")[:7].ljust(7))
        turn = int((self._now() - self.screen.created) / INFO_TIME) % len(pairs)
        for n, (text, color) in enumerate(pairs[turn]):
            self._line(("fact", n), self.COLUMN, 187 + 20 * n, text, 13, color)
        self._big_percent(percent, self.PERCENT_X, 188)

    def _stage_name(self, name):
        pass

    def _stage_hint(self, text):
        self._put("above", text, lambda: self._text(40, 6, text.center(30), GREY))

    # ---- screens ----



    def _draw_view(self, s):
        percent, elapsed = self._job()
        ready = elapsed > 0 or self.pd.status != "printing"
        if self.drawn.get(("block", "ready")) not in (None, ready) and not s.page:
            self._clear_block()
        self.drawn[("block", "ready")] = ready
        shown = percent if ready else self._start_percent()
        path = self.pd.file_name
        if s.page == 1:
            self._draw_hundred(shown)
            self._big_percent(shown, 218, 52)
            if self._put("side", ready, lambda: self.lcd.draw_rectangle(
                    1, BLACK, 208, 108, 319, 180)):
                for key in [k for k in self.drawn if isinstance(k, tuple) and (
                        k[0] == "digit" or k[1:] in (
                            ("caption",), ("title",), ("step",), ("left",)))]:
                    del self.drawn[key]
            if not ready:
                known = self.start and self.start.learned and (
                    self.start.left is not None)
                self._line("title", 208, 112, "Getting ready", 13, ORANGE)
                self._line("step", 208, 134, self._start_step(), 13, WHITE)
                self._line("left", 208, 156, self._minutes_left() if known else "", 9)
            else:
                self._put(("block", "caption"), 1,
                          lambda: self._image("g_remaining", 224, 116))
                self._digits(222, 138, self._estimate(elapsed)[0].replace(
                    " ", "")[:7].ljust(7))
        elif s.page == 2:
            self._draw_plot()
            self._legend()
        elif s.page == 3:
            self._draw_details(elapsed)
        else:
            row = self._draw_stage(s, path, True)
            self._job_name(path)
            if ready:
                self._view_block(elapsed, row, shown)
            else:
                self._draw_getting_ready()
                self._big_percent(shown, self.PERCENT_X, 188)
        self._draw_bar(shown, path if ready else None,
                       (0, 232, 319, 239) if s.page else None)
        x, y = 287, 214 if s.page else 232
        self._put(("block", "dots"), s.page, lambda: [
            self.lcd.draw_rectangle(1, ORANGE if n == s.page else LINE,
                                    x + 8 * n, y, x + 8 * n + 4, y + 4)
            for n in range(PAGES)])

    def _view_block(self, elapsed, row, percent):
        remain, ends = self._estimate(elapsed)
        message = ascii_text(self._message_text() or "")
        layer = " ".join(row)
        if len(layer) > 13:
            layer = layer.replace(" of ", "/")
        heat = [(("%s %d/%d" % ((name,) + self._heaters()[step]))[:13], WHITE)
                for step, name in (("nozzle", "Noz"), ("bed", "Bed"))]
        pairs = [(("Ends " + ends, WHITE), (layer, GREY)), heat]
        if message:
            pairs = [((message[:13], WHITE), (message[13:26], WHITE)), pairs[1]]
        self._columns("g_remaining", remain, pairs, percent)

    def _draw_getting_ready(self):
        start = self.start
        if start is None:
            return
        if self.drawn.get(("block", "skipped"), start.skipped) != start.skipped:
            self._clear_block()
        self.drawn[("block", "skipped")] = set(start.skipped)
        self._job_name(self.pd.file_name)
        known = start.learned and start.left is not None
        self._line("title", 8, 186, "Getting ready", 14, ORANGE)
        self._line("note", 124, 186, self._minutes_left() if known else "", 9)
        icons, places, x = {"homing": "home", "mesh": "mesh", "load": "mesh"}, [], 8
        for step in start.steps:
            if step in start.skipped:
                continue
            text, width = "", 0
            if step not in icons:
                goal = start.goals.get(step, 0.)
                text = "%d/%d" % (self._heaters()[step][0], goal)
                if step in start.done or not goal:
                    text = "%d" % goal if goal else ""
                width = 7 if goal >= 100 or step == "nozzle" else 6
            places.append((step, icons.get(step, step), text, x, 208, width))
            x += 30 + 8 * width if width else 26
        self._start_steps(places)

    def _legend(self):
        for n, (step, name, color) in enumerate((("nozzle", "Nozzle", ORANGE),
                                                 ("bed", "Bed", BLUE))):
            text = ("%d/%d" % self._heaters()[step]).ljust(8)
            self._put(("detail", step), text, lambda n=n, t=text, w=name, c=color: (
                self._text(244, 60 + 52 * n, w, c),
                self._text(244, 78 + 52 * n, t)))

    def _draw_done(self, s):
        stats = self._status("print_stats")
        self._draw_stage(s, s.path, False)
        self._draw_bar(100)
        self._job_name(s.path)
        end = time.localtime(time.time() - (self._now() - s.created))
        first = ("Print done", ORANGE)
        self._columns("g_elapsed", hhmm(stats.get("print_duration", 0.)), (
            (first, ("Click: more", GREY)),
            (first, (time.strftime("Ended %H:%M", end), GREY)),
            (first, ("Used %.1f m" % (stats.get("filament_used", 0.) / 1000.), GREY)),
        ), 100)

    def _draw_again(self, s):
        self._draw_stage(s, s.path, False)
        self._draw_bar(100)
        self._job_name(s.path)
        self._line("info", 8, 183, "Print done", 13, ORANGE)
        self._buttons(("Print again", "Close"), s.sel, 206)

    def _draw_start(self, s):
        self._draw_stage(s, s.path, False)
        movie = self.movie[1] if self.movie[0] == s.path else None
        info, left = s.info, self.spool["left"] if self.spool else None
        short = left is not None and info.get("grams", 0) > left
        grams = "%dg" % round(info["grams"]) if info.get("grams", 0) >= .5 else ""
        pauses = len(self._pauses(s.path))
        self._job_name(s.path)
        if s.scrub is not None and movie:
            total = len(movie.layers)
            text = "Layer %d of %d" % (s.scrub + 1, total)
            note, color = "Click: menu", ORANGE
            self._draw_bar(100 * (s.scrub + 1) // total, s.path)
        else:
            material = " ".join(t for t in (info.get("type", ""), grams) if t)
            text = "  ".join(t for t in (info.get("time", ""), material) if t)
            note = "%d pause%s" % (pauses, "" if pauses == 1 else "s") if (
                pauses) else self._spool_left() and self._spool_left() + " left"
            color = ORANGE if short else WHITE
            self._draw_bar(0, s.path)
        self._line("info", 8, 183, text, 24, color)
        self._line("note", 208, 183, (note or "").rjust(13), 13,
                   ORANGE if short and not pauses else GREY)
        self._buttons(("Print", "Back") + (("Layers",) if movie else ()), s.sel, 206)

    def _pick_block(self, title, count, hint, note):
        self._job_name(self.screen.path)
        self._line("title", 8, 183, "Pause before", 13)
        self._line("layer", 116, 183, title, 11, ORANGE)
        self._line("count", 212, 183, count.rjust(12), 12)
        self._line("hint", 8, 210, hint, 25, WHITE)
        self._line("note", 212, 210, note.rjust(12), 12)

    def _skip_block(self, title, count, hint):
        self._line("title", 8, 163, "Skip a part", 25)
        self._line("count", 212, 163, count.rjust(12), 12)
        self._line("part", 8, 185, title, 38, ORANGE)
        self._line("hint", 8, 210, hint, 38, WHITE)

    def _draw_print(self, s):
        percent, elapsed = self._shown_percent()
        path = self.pd.file_name
        name = os.path.splitext(os.path.basename(path or ""))[0]
        name = ascii_text(self._message_text() or name)
        if len(name) > self.COLS:
            name += "   "
            start = max(0, self.marquee - 1) * 3 % len(name)
            name = (name[start:] + name)[:self.COLS]
        self._put("name", name, lambda: self._text(8, 36, name.ljust(self.COLS)))
        self._draw_bar(percent, path, (8, 54, 311, 61))
        self._big_percent(percent, 222, 62)
        facts = self._print_facts(elapsed)
        turn = int((self._now() - s.created) / INFO_TIME) % len(facts)
        caption, value = facts[turn]
        self._put("caption", caption, lambda: self._text(
            8, 68, caption.ljust(24), GREY))
        self._put("value", value, lambda: self._text(8, 86, value[:24].ljust(24)))

        def dots():
            self.lcd.draw_rectangle(1, BLACK, 8, 107, 80, 111)
            for n in range(len(facts)):
                self.lcd.draw_rectangle(1, WHITE if n == turn else LINE,
                                        8 + 9 * n, 107, 12 + 9 * n, 111)
        self._put("turn", (turn, len(facts)), dots)
        paused = self.pd.status == "paused"
        self._draw_tiles(120, "r_paused" if paused else "r_print",
                         ("tune", "resume" if paused else "pause", "stop"), s.sel, 0)

    def _draw_graph(self, s):
        self._draw_plot()
        self._legend()
        self._put("hint", 1, lambda: (
            self._text(244, 164, "Last", GREY), self._text(244, 180, "7 min", GREY)))

    def _mesh_block(self, s, low, high):
        lines = ("", "", "") if low is None else (
            "High %+.2f" % high, "Low  %+.2f" % low, "%.3f mm" % (high - low))
        for n, text in enumerate(lines):
            text = text[:10].ljust(10)
            self._put(("block", "info", n), text, lambda y=56 + 20 * n, t=text, n=n:
                      self._text(232, y, t, ORANGE if n == 2 else WHITE))
        self._buttons(("Measure", "Back"), s.sel, 134, 232, 80, True)


LAYOUTS = {"upright": E3v3seUI, "sideways": WideUI}


def load_config(config):
    ui = config.getchoice("layout", LAYOUTS, "upright")(config)
    config.get_printer().add_object("e3v3se_display", ui)
    return ui
