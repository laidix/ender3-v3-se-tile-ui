# Tile-style UI for the stock Ender-3 V3 SE display.
# Needs the matching display firmware (ender3-se-ui-display.tft).
#
# This file may be distributed under the terms of the GNU GPLv3 license.
import array, base64, bisect, collections, datetime, json, logging, os, random, re
import socket, struct, subprocess, sys, tempfile, threading, time
import unicodedata, urllib.request, zlib
from . import e3v3se_display, serial_bridge
from .TJC3224 import TJC3224_LCD

IMAGES = {
    "i_home": (27, 111), "pick_control": (12, 158),
    "pick_filament": (17, 158), "pick_macros": (15, 158),
    "pick_preheat": (12, 71), "pick_print": (6, 158),
    "pick_settings": (17, 71), "r_print": (6, 140), "stat_bed": (0, 97),
    "stat_fan": (0, 13), "stat_nozzle": (0, 82), "stat_speed": (0, 105),
    "t_main": (12, 33), "tile_control": (12, 141), "tile_filament": (6, 71),
    "tile_macros": (17, 141), "tile_preheat": (9, 141),
    "tile_print": (9, 158), "tile_settings": (9, 71)}

# Main screen: name, x and y of each tile
TILES = {
    "sideways": (
        ("print", 6, 41),
        ("preheat", 126, 41),
        ("filament", 191, 41),
        ("control", 256, 41),
        ("settings", 126, 103),
        ("macros", 256, 103),
    ),
    "upright": (
        ("print", 6, 42),
        ("preheat", 162, 42),
        ("filament", 162, 103),
        ("control", 6, 164),
        ("settings", 84, 164),
        ("macros", 162, 164),
    ),
}
SIZES = {
    "sideways": {
        "print": (114, 118),
        "preheat": (58, 56),
        "filament": (58, 56),
        "control": (58, 56),
        "settings": (123, 56),
        "macros": (58, 56),
    },
    "upright": {
        "print": (150, 116),
        "preheat": (72, 55),
        "filament": (72, 55),
        "control": (72, 56),
        "settings": (72, 56),
        "macros": (72, 56),
    },
}

# Fonts of the display file: number, height, width of each letter from the space on
FONTS = {
    "small": (2, 18, bytes((
        7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7,
        7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7,
        7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7,
        7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7,
        7, 7, 7))),
    "text": (3, 22, bytes((
        9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9,
        9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9,
        9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9,
        9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9,
        9, 9, 9))),
    "large": (4, 36, bytes((
        15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15,
        15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15,
        15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15,
        15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15,
        15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15,
        15, 15, 15, 15, 15, 15, 15, 15, 15, 15))),
    "huge": (5, 48, bytes((
        1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 34, 34, 34, 34, 34,
        34, 34, 34, 34, 34, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1,
        1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1,
        1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1,
        1, 1, 1, 1, 1, 1))),
    "title": (6, 26, bytes((
        11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11,
        11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11,
        11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11,
        11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11,
        11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11,
        11, 11, 11, 11, 11, 11, 11, 11, 11, 11))),
}

# Large clock digits: width and rectangles (x0, y0, x1, y1), one byte each
BIG_DIGITS = {
    "0": (43,
        "0f051b050d061d060b071f070a08200808092109080a220a070b230b060c240d"
        "050e120e180e250e050f100f1a0f250f05100f101b10251004110e121c112612"
        "04130d2c1d13262c131b171b111c191e101f1a1f1120192212231823042d0e2d"
        "1c2d262d052e0e2e1c2e252e052f0f2f1b2f252f053011301930253005312431"
        "063224320733233408352235093621360a3720370c381e380e391c39123a183a"),
    "1": (43,
        "12051c0510061d060f071d070d081d080c091d090b0a1d0a090b1d0b080c1d0c"
        "060d1d0d050e1d100511101113111d2f05120f1205130e1305140c1405150b15"
        "05160916051708170518071806302739"),
    "2": (43,
        "10051a050d061d060b071f070a08200809092109080a220a070b230b060c240d"
        "050e130e160e240e050f100f190f250f04100f111a1025101b11251204120e14"
        "1b13261404150d151c1526151b1625191a1a251a191b241c181d231d171e231e"
        "161f221f15202120142121211322202211231f2310241e240f251d250e261c26"
        "0d271b270c281a280b2918290a2a172a092b162b082c152c072d142d062e132e"
        "052f122f05302639"),
    "3": (43,
        "0605240e190f230f181022101611201115121f1214131e1313141d1412151c15"
        "11161b1610171a170e1819180e191c190e1a1e1a0e1b201b0e1c211c0e1d221d"
        "0e1e231e0e1f2420182125211a2225221b2325231b2426241c25262d042c0d2c"
        "042d0e2e1b2e262e042f0f2f1a2f252f04301030193025300531253105322432"
        "06332433063423340735223508362136093720370b381e380d391c39123a183a"),
    "4": (43,
        "17052105160621071508200814091f0a130b1e0b120c1d0d110e1c0e100f1b0f"
        "0f101a110e1219120d1318140c1517150b1616170a18151809191419081a141a"
        "081b131b071c121c1b1c2426061d111e051f101f04200f2104220e2204230d26"
        "0427242f1a3024301b312439"),
    "5": (43,
        "060523050506240e050f0f170518191805191d19051a1f1a051b201b051c221c"
        "051d231e051f2420062125211a2225221b2325231b2426241c25262d042c0d2c"
        "042d0e2e1b2e252e042f0f2f1a2f252f04301030193025300531253105322432"
        "063324330634233407352235083621360a3720370b381e380d391c39123a183a"),
    "6": (43,
        "13051e0512061e0612071d0711081d0811091c09100a1b0b0f0c1a0d0e0e190e"
        "0e0f180f0d1018100c1117120b1316130b1415140a1515150a16141609171417"
        "091813180819131919191a19081a121a151a1f1a071b111b141b211b071c221c"
        "061d231d061e241e051f241f052025200521132116212521042210221a222622"
        "04230f231b23262304240e241c24262403250d2c1c2527251d26272c042d0d2d"
        "1d2d262d042e0e2e1c2e262e042f0f2f1b2f262f043010301a30263005311231"
        "1831253105322532063324330734233408352235093621360a3720370c381f38"
        "0e391c39123a183a"),
    "7": (43,
        "0405280e040f0e161d0f280f1c1027111c1226121b1326131b1425141a152515"
        "1a162416191724181819231a171b221c171d211d161e211e161f201f15202020"
        "15211f2114221f2313241e2513261d2612271d2712281c2811291c29112a1b2a"
        "102b1b2c0f2d1a2e0e2f19300e3118310d3218320d3317330c3417340c351635"
        "0b3616370a381539"),
    "8": (43,
        "0f051b050d061d060b071f070a08210808092209070a230b060c240c060d130d"
        "160d240d050e110e190e250e050f100f1a0f250f05100f101b10251005110e16"
        "1c11251605170f171b172517061810181a1824180619111919192419071a141a"
        "161a231a081b221b091c211c0b1d1f1d0c1e1e1e091f211f0820222007212321"
        "06222422052311231923252305240f241b24252404250e251c25262504260d26"
        "1d26262703270d281d28272903290c2b1e2a272a1d2b272d032c0d2d032e0e2e"
        "1c2e272e042f0e2f1c2f262f043010301a302630043112311831263105322532"
        "0633243407352335083622360a3720370b381f380e391c39123a183a"),
    "9": (43,
        "0f051b050c061d060a071f070908210808092209070a230a060b240c050d250d"
        "040e110e190e250e040f0f0f1b0f260f04100e111c10261103120d191d122612"
        "1d132719041a0e1a1c1a261a041b0f1b1b1b261b041c101c1a1c261c051d111d"
        "191d261d051e251e061f251f07202421082224220a2323230b2423240d252225"
        "1126152617262226162721271628202815292029142a1f2b132c1e2d122e1d2f"
        "11301c3010311c3110321b320f331a340e3519350d3619360d3718370c381838"
        "0c391739"),
    ":": (26,
        "0912101208131113071412140615131a071b121c091d101d0b1e0e1e092e102e"
        "082f112f073012300631133607371238093910390b3a0e3a"),
}

# Signs of questions and messages, 36 x 36: color and the rectangles that are drawn
# in full, 2/3 and 1/3 of it, see tools/make_badges.py
BADGES = {
    "stop": ((232, 56, 48), (
        "05001e0003012001020221020103220400052309000a0b0a180a230a000b0a0b1a0b2318000c"
        "091700180a1919192319001a231e011f2220022121210322202205231e23",
        "040004001f001f000201020121012101010201022202220200040004230423040c0a170a190b"
        "190b0a0c0a17191819180b190b1918191819001f001f231f231f012101212221222102220222"
        "21222122042304231f231f23",
        "03000300200020000003000323032303190c19170c1917190020002023202320032303232023"
        "2023",
    )),
    "error": ((232, 56, 48), (
        "05001e0003012001020221020103220400052308000909090d0916091a092309000a080c0e0a"
        "150a1b0a230c0f0b140b100c130c000d090d110d120d1a0d230d000e0a0e190e230e000f0b0f"
        "180f230f00100c101710231000110d121611231200130c131713231300140b14181423140015"
        "0a151915231500160916111612161a16231600170819101713171b1723190f1814180e191519"
        "001a091a0d1a161a1a1a231a001b231e011f2220022121210322202205231e23",
        "040004001f001f000201020121012101010201022202220200040004230423040c090c091709"
        "17090d0a0d0a160a160a0e0b0e0b150b150b090c090c0f0c0f0c140c140c1a0c1a0c0a0d0a0d"
        "100d100d130d130d190d190d0b0e0b0e110e120e180e180e0c0f0c0f170f170f0d100d101610"
        "16100e110e12151115120d130d13161316130c140c14171417140b150b151115121518151815"
        "0a160a16101610161316131619161916091709170f170f17141714171a171a170e180e181518"
        "15180d190d19161916190c1a0c1a171a171a001f001f231f231f012101212221222102220222"
        "21222122042304231f231f23",
        "030003002000200000030003230323030a090a0919091909090a090a1a0a1a0a091909191a19"
        "1a190a1a0a1a191a191a00200020232023200323032320232023",
    )),
    "warn": ((255, 196, 0), (
        "11031303100413040f0514060e0715070d0816090c0a170a0c0b100b130b170b0b0c0f0c140c"
        "180c0a0d0f0e140d190e090f0f10140f1a1008110f1214111b1114121c1307130f1306140f15"
        "14141d1505160f1614161e1605171e170418101813181f1803190f1914192019031a0e1a151a"
        "201a021b0e1b151b211b021c0f1c141c211c011d101d131d221d011e2220",
        "100310030f040f04140414040e060e06150615060c090c09170917090b0b0b0b110b120b180b"
        "180b1a0e1a0e081008101b101b1007120712051505151e151e15101610161316131604170417"
        "1f171f1711181218021a021a0f1a0f1b141a141b211a211a011c011c221c221c111d121d001e"
        "001f231e231f",
        "110212020e050e05150515050d070d0716071607180a180a0a0c0a0c100c100c130c130c190c"
        "190c090e090e071107111c111c11061306131d131d13041604161f161f160318031820182018"
        "1019101913191319221b221b101c101c131c131c001d001d231d231d02212121",
    )),
    "done": ((56, 190, 96), (
        "05001e0003012001020221020103220400052309000a180a1d0a230d000b170b000c160d000e"
        "150e1c0e230e000f140f1b0f230f001008100b1013101a102310001107110c11121119112312"
        "001206130d1211120e13101318132313001407140f140f141714231400150815161523150016"
        "09161516231600170a171417231700180b181318231800190c1912192319001a0d1a111a231a"
        "001b231e011f2220022121210322202205231e23",
        "040004001f001f00020102012101210101020102220222020004000423042304190a190a1c0a"
        "1c0a180b180b170c170c09100a100b110b11071207130c120c1212121212181218120d130d13"
        "1113111317131713081408140e140e14101410141614161409150915151515150a160a160b17"
        "0b170c180c180d190d190e1a0e1a001f001f231f231f01210121222122210222022221222122"
        "042304231f231f23",
        "030003002000200000030003230323031c0d1c0d1b0e1b0e150f150f1a0f1a0f141014101910"
        "1910131113110f150f15141614161317131712181218101a101a002000202320232003230323"
        "20232023",
    )),
    "info": ((56, 140, 240), (
        "05001e0003012001020221020103220400052306000710071307230700080f08140823080009"
        "0e0a1509230a000b0f0c140b230c000d230e000f0f1c140f231c001d231e011f222002212121"
        "0322202205231e23",
        "040004001f001f00020102012101210101020102220222020004000423042304110712070f09"
        "0f0914091409100c100c130c130c100f100f130f130f101c101c131c131c001f001f231f231f"
        "01210121222122210222022221222122042304231f231f23",
        "030003002000200000030003230323030f0a0f0a140a140a110c120c110f120f002000202320"
        "23200323032320232023",
    )),
    "save": ((56, 140, 240), (
        "05001e00030120010202210201032204000510051305230500060f0c1406230c000d0a100e0d"
        "0f0d140d150d190d23100f0e0f0e140e140e00110b111811231100120c121712231200130d13"
        "1613231300140e14151423140015061c0b150f15141518151d15231c0b161819001d071d1c1d"
        "231d001e231e011f2220022121210322202205231e23",
        "040004001f001f00020102012101210101020102220222020004000423042304110512050b0d"
        "0b0d180d180d0b100b10181018100c110c11171117110d120d12161216120e130e1315131513"
        "0f140f1414141414071507150a150a151015101513151315191519151c151c15081d1b1d001f"
        "001f231f231f01210121222122210222022221222122042304231f231f23",
        "0300030020002000000300032303230310061006130613061008100e0c0d0d0d160d160d0e0e"
        "0e0e150e150e0f0f0f0f140f140f0716071c0a160a19191619191c161c1c0020002023202320"
        "0323032320232023",
    )),
    "wait": (None, (
        "05001e0003012001020221020103220400052305000609061a062306000708091b072309000a"
        "0a0c0f0a150a190a230c0f0b140c000d0b0d100d130d180d230d000e0c0e110e120e170e230e"
        "000f0d10160f231000110e121511231200130d141613231400150c1511151215171523150016"
        "0b16101613161816231600170a190f171418191723190f191519001a081c1b1a231c001d091d"
        "1a1d231d001e231e011f2220022121210322202205231e23",
        "040004001f001f000201020121012101010201022202220200040004230423040a0619060e0a"
        "0e0b150b150b0e100e10151015100f110f12141114120e130e13151315130e180e1915181518"
        "0a1d191d001f001f231f231f01210121222122210222022221222122042304231f231f23",
        "03000300200020000003000323032303090909091a091a090b0a0b0c180a180c0c0d0c0d140d"
        "140d170d170d100e100e130e130e110f120f111412140d150d1510151015131513150c160c16"
        "171617160b170b1918171819091a091a0f1a141a1a1a1a1a0020002023202320032303232023"
        "2023",
    )),
    "heat": (None, (
        "05001e00030120010202210201032204000508070c051005130517051b0523050d060f071406"
        "17061c06230715071707000809090e081008150818081d08230c0e09110b16091809000a0a0a"
        "160a190a000b090c160b180b0e0c100c150c180c000d080d0d0d0f0e150d170d1c0d230e000e"
        "070e140e160e000f06140c0f0e0f130f15101b0f230f0b100e101a1023130b110d1312111512"
        "131315140c140e141b142316001507150c150f16141516150016081614161716001709170b17"
        "1017131718171a1723170018231a001b051d1e1b231d001e061e1d1e231e011f222002212121"
        "0322202205231e23",
        "040004001f001f00020102012101210101020102220222020004000423042304090509050b05"
        "0b05180518051a051a050c060c06100610071b061b06140714070d080d081c081c080a090a09"
        "1509150b190919090a0b0a0b190b190b100d100d140d140d0c0e0c0e1b0e1b0e070f070f0b0f"
        "0b0f160f160f1a0f1a0f121012100a110a120e110e131911191212131213071407140b140b14"
        "161416141a141a1410161016131613160a170a171117121719171917071e1c1e001f001f231f"
        "231f01210121222122210222022221222122042304231f231f23",
        "030003002000200000030003230323030a050a05110512051905190513061306090709071807"
        "180711081108120a120a0d0c0d0c110c110c1c0c1c0c090d090d180d180d080e080e130e130e"
        "170e170e0f0f0f0f071007100a100a10161016101910191011111112071307130a130a131613"
        "1613191319130f140f14081508151315131517151715091609160b160b16181618161a161a16"
        "061b061b1d1b1d1b061d061d1d1d1d1d00200020232023200323032320232023",
    )),
}
BADGE_OF = {"stop": "stop", "halted": "stop", "restart": "warn", "gone": "warn",
            "material": "warn", "save": "save", "wait": "wait", "pid": "heat"}

# Signs that take the place of characters we do not need, see tools/make_fonts.py
MORE = "^"

TITLES = {
    "main": "Ender-3 V3 SE", "printing": "Printing", "paused": "Paused",
    "preheat": "Preheat", "move": "Move axis", "macros": "Macros",
    "settings": "Settings", "info": "Info", "files": "Print", "tune": "Tune",
    "stop": "Stop the print?", "message": "Message", "halted": "Emergency stop",
    "wait": "Please wait",
    "filament": "Filament", "skip": "Skip a part", "graph": "Temperatures",
    "gone": "Skip this part?", "change": "Change filament",
    "calib": "Calibration", "screen": "Screen", "which": "Material", "material": "Wrong filament?",
    "fantest": "Fan test", "pid": "Heater tuning", "probe": "Z offset", "mesh": "Bed mesh", "stats": "Statistics", "system": "System",
    "spool": "Spools", "save": "Save?", "control": "Control",
    "heat": "Temperature", "sensors": "Sensors", "restart": "Restart Klipper?",
    "load": "Load filament", "unload": "Unload filament",
}

LABELS = {
    "back": "Back", "nozzle": "Nozzle", "bed": "Bed", "fan": "Fan",
    "speed": "Speed", "flow": "Flow", "zoff": "Z offset", "home": "Auto home",
    "motor": "Disable motors", "cool": "Cooldown", "pla": "PLA", "petg": "PETG",
    "tpu": "TPU", "mx": "Move X", "my": "Move Y", "mz": "Move Z",
    "me": "Extruder", "ok": "OK", "stop": "Stop", "keep": "Keep printing",
    "savez": "Save Z offset", "filament": "Filament", "skip": "Skip a part",
    "graph": "Temperatures", "mesh": "Bed mesh", "stats": "Statistics",
    "system": "System", "info": "Info", "spool": "Spool", "load": "Load filament",
    "unload": "Unload filament", "more": "Load more", "continue": "Continue",
    "done": "Done", "later": "Not now", "savenow": "Save", "cancel": "Cancel",
    "macros": "Macros", "axis": "Move axis", "heat": "Temperature",
    "level": "Level the bed", "sensors": "Sensors",
    "restart": "Restart Klipper", "purge": "Purge", "gone": "Skip",
    "change": "Change filament", "swap": "Change", "calib": "Calibration",
    "phone": "On your phone", "screen": "Screen", "fantest": "Fan test", "start": "Start", "print": "Print",
}


def rgb(r, g, b):
    return (r >> 3) << 11 | (g >> 2) << 5 | b >> 3


BLACK, WHITE = 0x0000, 0xFFFF
ORANGE = rgb(255, 110, 16)
GREY = rgb(150, 150, 150)
PANEL = rgb(40, 40, 40)  # multiples of 8 stay neutral with 16 bits
TRACK = rgb(72, 72, 72)  # what is left of a bar, and lines on a card
GLASS = 56, 72, 88  # tones of what is not printed yet
LINE = rgb(60, 60, 60)

ACCENTS = {"orange": (255, 110, 16), "green": (112, 196, 48)}
BLUE = rgb(70, 160, 255)
HELP = "https://laidix.github.io/ender3-v3-se-tile-ui/#help"
YELLOW = rgb(255, 196, 0)
LIGHT = rgb(200, 200, 200)

ROW_Y = 38
ROW_H = 33
TEXT_FONT = 0x01


def ascii_text(text):
    """The fonts have no letters with accents: \u00fc becomes u."""
    text = unicodedata.normalize("NFKD", str(text).replace("\u00df", "ss"))
    return "".join(c for c in text if not unicodedata.combining(c)).encode(
        "ascii", "replace").decode()


# Letters with accents take the place of signs that are hardly ever needed. The
# same list is in tools/make_fonts.py
ACCENTED = dict(zip("\u00e4\u00f6\u00fc\u00c4\u00d6\u00dc\u00df"
                    "\u00e0\u00e8\u00e9\u00ec\u00f2\u00f9", "{|}~\\$@<>=&*;"))
SIMILAR = dict(zip("{|}~\\$@<>=&*;", "(/)-/Sa():+x,"))


def raw_width(text, font):
    widths = FONTS[font][2]
    return sum(widths[ord(ACCENTED.get(c, c)) - 32] for c in text)


def text_width(text, font):
    return raw_width(ui_text(text), font)


def ui_text(text):
    """Only what our fonts can show. The degree sign has the place of `."""
    text = unicodedata.normalize("NFC", str(text).replace("\u00b0", "`"))
    return "".join(c if c in ACCENTED else SIMILAR.get(c, c) if " " <= c <= "~"
                   else ascii_text(c) if c > "~" else " " for c in text)


def font_codes(text):
    """The letters under the numbers that they have in the display file."""
    return "".join(ACCENTED.get(c, c) for c in text)


# ---- languages ----

def read_languages():
    """The files in the folder `languages` beside this module, by their names."""
    folder = os.path.join(os.path.dirname(os.path.realpath(__file__)), "languages")
    found = {"en": {"name": "English", "texts": {}}}
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        names = []
    for name in names:
        if name.endswith(".json"):
            try:
                with open(os.path.join(folder, name), encoding="utf-8") as f:
                    language = json.load(f)
                if isinstance(language["texts"], dict) and language["name"]:
                    found[name[:-5]] = language
            except (OSError, ValueError, KeyError, TypeError):
                logging.exception("e3v3se_ui: could not read the language %s", name)
    return found


LANGUAGES = read_languages()
language = LANGUAGES["en"]


def set_language(code):
    global language
    language = LANGUAGES.get(code, LANGUAGES["en"])


def tr(text):
    """A text in the language of the screen; English if nobody translated it."""
    return language["texts"].get(text) or text


def day_name(when, short=False):
    names = language.get("short" if short else "days")
    return names[when.tm_wday] if names else time.strftime(
        "%a" if short else "%A", when)


def long_date(when):
    months = language.get("months")
    month = months[when.tm_mon - 1] if months else time.strftime("%B", when)
    return language.get("date", "{day}, {number} {month}").format(
        day=day_name(when), number=when.tm_mday, month=month)


def first_up(text):
    return text[:1].upper() + text[1:]


def cut(text, font, width):
    """As many letters as there is room for."""
    widths, size = FONTS[font][2], 0
    for n, c in enumerate(ui_text(text)):
        size += widths[ord(ACCENTED.get(c, c)) - 32]
        if size > width:
            return ui_text(text)[:n]
    return ui_text(text)


def fit(text, font, width):
    """Shorten a text and mark that something is missing."""
    text = ui_text(text)
    if raw_width(text, font) <= width:
        return text
    return cut(text, font, width - raw_width("..", font)).rstrip() + ".."


def wrap(text, font, width):
    lines, line = [], ""
    for word in ui_text(text).split():
        longer = line + " " + word if line else word
        if line and raw_width(longer, font) > width:
            lines.append(line)
            longer = word
        while raw_width(longer, font) > width:
            part = cut(longer, font, width)
            lines.append(part)
            longer = longer[len(part):]
        line = longer
    return lines + [line] if line else lines


def first_fit(texts, font, width):
    """The first of some texts that is short enough."""
    texts = (texts,) if isinstance(texts, str) else texts
    return next((text for text in texts if text_width(text, font) <= width), texts[-1])


def short_time(seconds):
    """Fits into a tile."""
    minutes = int(seconds) // 60
    return "%d min" % minutes if minutes < 60 else "%d:%02d h" % divmod(minutes, 60)


def long_time(seconds):
    minutes = int(seconds) // 60
    if minutes < 60:
        return "%d min" % minutes
    return "%d h %02d min" % (minutes // 60, minutes % 60)


THUMB = 114
SMALL_THUMB = 96  # beside the list of files
INTRO_STEP = .11  # between two tiles when the main screen appears after a start
PREVIEW_WAIT = .3  # the knob has to rest that long before a preview is drawn
LOADING_WAIT = .8
SETTLE_TIME = 1.5
HOLD_STEP = .8  # of the countdown 3, 2, 1, it begins after the .8 s of a long click
STOP_LIMIT = .08  # the emergency stop waits no longer for the display
PAGES = 3  # the model, the temperatures, more numbers
VERSION = "2.0"  # also on the start-up picture of the display file
CONTROLS_TIMEOUT = 15.
# Klipper sends up to 59 bytes at once and needs 4 of them for itself. A longer
# message is never sent, and everything after it waits for ever
MESSAGE_LIMIT = 55
SETTINGS = "~/.config/e3v3se_ui.json"  # what was changed on the screen
# Name in SETTINGS, name on the screen, values and their names
CHOICES = (
    ("language", "Language", tuple(
        (code, LANGUAGES[code]["name"]) for code in sorted(
            LANGUAGES, key=lambda code: (code != "en", LANGUAGES[code]["name"])))),
    ("sort", "Sort files", (("time", "Newest"), ("name", "Name"))),
    ("close", "Close menus", ((0, "Never"), (30, "30 s"), (60, "1 min"),
                              (180, "3 min"))),
    ("dim", "Dim after", ((60, "1 min"), (300, "5 min"), (900, "15 min"),
                          (0, "Never"))),
    ("clock", "Idle clock", ((True, "On"), (False, "Off"))),
    ("left", "Big time left", ((True, "On"), (False, "Off"))),
    ("popups", "Messages", ((True, "On"), (False, "Off"))),
    ("sounds", "Sounds", (("all", "All"), ("events", "No clicks"), ("off", "Off"))),
    ("moves", "Animations", ((True, "On"), (False, "Off"))))
# The beeper has only one tone, so a sound is on, off, on ... in milliseconds
SOUNDS = {"turn": (4,), "click": (12,), "hold": (40,), "ask": (60, 80, 60),
          "warn": (120, 100, 120), "pause": (200, 150, 200),
          "done": (80, 80, 80, 80, 300), "error": (400, 200, 400, 200, 400)}
CLICKS = ("turn", "click")
MATERIALS = (("pla", (200, 60)), ("petg", (230, 80)), ("abs", (240, 90)),
             ("asa", (250, 95)), ("tpu", (220, 50)))

# Screens with the model at the top and a block that depends on the screen below
STAGES = ("view", "print", "start", "begin", "done", "pick", "skip")


MODEL = 1  # first value of the model in a picture, see e3v3se_layers.py


def model_palette(base):
    """Colors for: nothing, and the model in three tones each.

    To be printed (like dark glass), printed and skipped.
    """
    return ([PANEL] + [rgb(v, v, v) for v in GLASS]
            + [rgb(*[int(c * k) for c in base]) for k in (.56, .78, 1.)]
            + [rgb(*[int(c * k) for c in (150, 44, 44)]) for k in (.56, .78, 1.)])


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
    """A solid model and the layer that makes each point, by e3v3se_layers.py."""

    def __init__(self, path):
        with open(path, "rb") as f:
            size = struct.unpack(">I", f.read(4))[0]
            head = json.loads(f.read(size).decode())
            parts = [zlib.decompress(f.read(size)) for size in head["parts"]]
        self.names, self.clock = head.get("names", []), head.get("clock", [])
        self.width, self.height = head["width"], head["height"]
        self.layers = head["layers"]
        self.empty, births, self.owners = parts
        self.births = array.array("H")
        self.births.frombytes(births)
        if sys.byteorder == "big":
            self.births.byteswap()
        # The points of the model in the order in which they are printed
        self.order = sorted((n for n, v in enumerate(self.empty) if v >= MODEL),
                            key=self.births.__getitem__)
        self.starts = [self.births[n] for n in self.order]

    def find(self, position):
        """The layer at a place in the file, -1 before the first."""
        return bisect.bisect_right(self.layers, position) - 1

    def image(self, layer):
        """The model in color up to and with a layer."""
        picture = bytearray(self.empty)
        for n in self.order[:bisect.bisect_right(self.starts, layer)]:
            picture[n] += 3
        return bytes(picture)

    def changes(self, old, new, colors):
        rows, width = [], self.width
        for start in range(0, len(new), width):
            a, b = old[start:start + width], new[start:start + width]
            rows.append([] if a == b else [
                colors[q] if q != p else None for p, q in zip(a, b)])
        return find_rects(rows, 0)


def time_part(clock, position):
    """Part of the printing time that has passed at a file position."""
    n = bisect.bisect_right(clock, [position, 2.])
    if n == 0 or n == len(clock):
        return clock[-1][1] if n else 0.
    (at, part), (later, more) = clock[n - 1], clock[n]
    return part + (more - part) * (position - at) / max(1, later - at)


def loading_cube(height):
    """Rows of palette numbers: a cube that is filled up to a height."""
    half, tall = 36, 44
    rows = []
    for y in range(-tall - half // 2, half // 2 + 1):
        row = []
        for x in range(-half, half + 1):
            edge = (half - abs(x)) // 2
            value = None
            for level, first in ((height, MODEL + 3), (tall, MODEL)):
                if level and abs(y + level) <= edge:
                    value = first + 2
                elif level and -level < y <= edge:
                    value = first + (0 if x < 0 else 1)
                if value is not None:
                    break
            row.append(value)
        rows.append(row)
    return rows


def is_near(rect):
    """The fast command has one byte for each number."""
    x0, y0, x1, y1 = rect
    return x0 < 256 and x1 - x0 < 255 and y1 < 256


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


def load_thumbnail(path, size=THUMB, levels=7):
    """PNG preview of a G-code file cropped and scaled."""
    with open(path, "rb") as f:
        text = f.read(1024 * 1024).decode("latin-1")
    found = []
    for match in re.finditer(r"; thumbnail begin (\d+)[x ](\d+)[^\n]*\n(.*?)"
                             r"; thumbnail end", text, re.S):
        found.append((min(int(match.group(1)), int(match.group(2))),
                      match.group(3)))
    found.sort(key=lambda t: t[0])
    big = [t for t in found if t[0] >= size]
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
    return scale_image(rows, bpp, box, size, levels)


def scale_image(rows, bpp, box, size, levels):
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
    return Thumbnail(out_w, out_h, out, levels)


class Thumbnail:
    def __init__(self, width, height, pixels, levels):
        self.levels = levels
        self.width, self.height, self.pixels = width, height, pixels
        light = sorted(sum(p) for row in pixels for p in row if p)
        low, high = light[len(light) // 50], light[-1 - len(light) // 50]
        span = max(1, high - low)
        self.shade = [[None if p is None else max(0, min(
            self.levels - 1, (sum(p) - low) * self.levels // span))
            for p in row] for row in pixels]

    def _tint(self, level, base):
        k = 0.35 + 0.65 * level / (self.levels - 1)
        return rgb(*[int(c * k) for c in base])

    def progress(self, top, bottom, line, base):
        """Rectangles for some rows; rows from `line` down are printed."""
        grey = [self._tint(n, (190, 196, 204)) for n in range(self.levels)]
        done = [self._tint(n, base) for n in range(self.levels)]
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


def read_pgm(data, levels):
    """Rows of a grey picture (P5), with only a few greys."""
    found = re.match(rb"P5\s+(?:#.*\n\s*)*(\d+)\s+(\d+)\s+255\s", data)
    if not found:
        raise ValueError("not a grey PGM picture")
    width, height = int(found[1]), int(found[2])
    data = data[found.end():found.end() + width * height]
    if width > 200 or height > 180 or len(data) < width * height:
        raise ValueError("the picture has to be 200 x 180 or smaller")
    table = bytes(round(v / 255. * (levels - 1)) for v in range(256))
    data = data.translate(table)
    return [list(data[n:n + width]) for n in range(0, width * height, width)]


def picture_rects(rows):
    """The most common grey, and {grey: rectangles} of everything else."""
    count = collections.Counter(v for row in rows for v in row)
    base = count.most_common(1)[0][0]
    found = {}
    for value, rect in find_rects(
            [[None if v == base else v for v in row] for row in rows], 0):
        found.setdefault(value, []).append(rect)
    return base, found


def without_time(name):
    """Slicers add the print time to the name, the screens show it anyway."""
    return re.sub(r"(?<=.)[_ ](?:\d+[dhms])+$", "", name)


def material_name(name):
    return name.upper() if len(name) < 5 else name.capitalize()


def same_material(a, b):
    """PLA+ and PLA-CF print like PLA; unknown ones never count as different."""
    a, b = (re.sub("[^A-Z0-9].*", "", str(t).upper()) for t in (a, b))
    return not a or not b or a.startswith(b) or b.startswith(a)


def seconds(text):
    units = {"d": 86400, "h": 3600, "m": 60, "s": 1}
    return sum(int(n) * units[u] for n, u in re.findall(r"(\d+) *([dhms])", text))


LETTERS = {number: (height, widths) for number, height, widths in FONTS.values()}


def drawing_time(frame):
    """Seconds the display needs for a command, measured with SCREEN_TIMING.

    Each command and each letter has its price, the size matters less.
    """
    code = frame[1]
    if code == 0x98:
        height, widths = LETTERS.get(frame[8], (24, b"\x0c" * 95))
        letters = [widths[c - 32] for c in frame[13:-4] if 32 <= c < 127]
        return .0045 + 5.5e-4 * len(letters) + 2.1e-6 * height * sum(letters)
    if code == 0x09:
        sizes = [frame[n + 2] * frame[n + 3] for n in range(4, len(frame) - 7, 4)]
        return .003 + 3.2e-4 * len(sizes) + 2.5e-7 * sum(sizes)
    if code == 0x5B:
        x0, y0, x1, y1 = struct.unpack(">4H", frame[2:10])
        return .0025 + 2.5e-7 * (x1 - x0 + 1) * (y1 - y0 + 1)
    return .006 if code == 0x97 else .001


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
        self.waiting = False
        self.closed = False  # after an emergency stop nothing gets through
        self.busy = 0.  # when the display has drawn everything, estimated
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
            if (not self.art or self.art[0][0] != color
                    or not is_near(self.art[0][1])):
                break
            x0, y0, x1, y1 = self.art[0][1]
            longer = frame + bytes((x0, y0, x1 - x0 + 1, y1 - y0 + 1))
            if count and bytes(self.data_frame_tail) in longer:
                break
            frame = longer
            self.art.popleft()
        return frame

    def fast_fill(self, color, rects, most=11):
        """Rectangles of one color, for the changed display program only."""
        waiting = [rects[n:n + most] for n in range(0, len(rects), most)][::-1]
        while waiting:
            part = waiting.pop()
            frame = struct.pack(">BBH", 0xAA, 0x09, color)
            for x0, y0, x1, y1 in part:
                frame += bytes((x0, y0, x1 - x0 + 1, y1 - y0 + 1))
            if bytes(self.data_frame_tail) in frame and len(part) > 1:
                half = len(part) // 2  # it would end in the middle
                waiting += [part[half:], part[:half]]
                continue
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
        self.waiting = False

    def redraw(self):
        self.dirty = True
        self.kick()

    def kick(self):
        if not self.running and not self.closed:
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
                    is_near(self.art[0][1])):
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
            elif self.waiting:
                self.waiting, self.dirty = False, True
                return self.reactor.NOW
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
            for n in range(0, len(frame), MESSAGE_LIMIT):
                self.serial.write(frame[n:n + MESSAGE_LIMIT])
            size, now = len(frame), self.reactor.monotonic()
            before = max(self.busy, now)
            self.busy = before + drawing_time(frame)
            # Only one command may wait in the display while it draws another:
            # its memory overflows otherwise and the rest is drawn as garbage
            return max(now + max(floor, size / 11000. + 0.0015), before)
        except Exception:
            logging.exception("e3v3se_ui: display write failed")
            self.clear()
            self.running = False
            return self.reactor.NEVER


def build_number():
    """First letters of the Git commit that is installed, empty without Git."""
    git = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), ".git")
    try:
        with open(os.path.join(git, "HEAD")) as f:
            head = f.read().strip()
        if head.startswith("ref: "):
            name = head[5:]
            try:
                with open(os.path.join(git, name)) as f:
                    head = f.read().strip()
            except OSError:
                with open(os.path.join(git, "packed-refs")) as f:
                    head = next((line.split()[0] for line in f
                                 if line.rstrip().endswith(" " + name)), "")
        return head[:7] if re.match("[0-9a-f]{40}", head) else ""
    except OSError:
        return ""


def qr_code(text):
    """Rows of a QR code, True is dark. Up to 106 bytes, lowest error correction."""
    data = text.encode("utf-8")
    version = next(n for n, room in enumerate((17, 32, 53, 78, 106), 1)
                   if len(data) <= room)
    words, extra = ((19, 7), (34, 10), (55, 15), (80, 20), (108, 26))[version - 1]
    size = 17 + 4 * version

    # Length, text, padding
    bits = "0100" + format(len(data), "08b") + "".join(format(b, "08b") for b in data)
    bits += "0000"[:words * 8 - len(bits)]
    bits += "0" * (-len(bits) % 8)
    code = [int(bits[n:n + 8], 2) for n in range(0, len(bits), 8)]
    code += [(0xEC, 0x11)[n % 2] for n in range(words - len(code))]

    # Reed-Solomon
    power, log = [0] * 512, [0] * 256
    value = 1
    for n in range(255):
        power[n] = power[n + 255] = value
        log[value] = n
        value = value << 1 ^ (0x11D if value & 128 else 0)
    poly = [1]
    for n in range(extra):
        longer = poly + [0]
        for k, factor in enumerate(poly):
            longer[k + 1] ^= power[log[factor] + n]
        poly = longer
    rest = code + [0] * extra
    for n in range(words):
        lead = rest[n]
        if lead:
            for k, factor in enumerate(poly):
                rest[n + k] ^= power[log[factor] + log[lead]]
    code += rest[words:]

    grid = [[None] * size for _ in range(size)]  # None: free for data

    def square(row, column, ring):
        for y in range(-ring, ring + 1):
            for x in range(-ring, ring + 1):
                if 0 <= row + y < size and 0 <= column + x < size:
                    grid[row + y][column + x] = max(abs(x), abs(y)) not in (
                        (2, 4) if ring == 4 else (1,))
    for row, column in ((3, 3), (3, size - 4), (size - 4, 3)):
        square(row, column, 4)
    for n in range(8, size - 8):
        grid[6][n] = grid[n][6] = n % 2 == 0
    if version > 1:
        square(size - 7, size - 7, 2)
    first = [(8, n) for n in (0, 1, 2, 3, 4, 5, 7, 8)] + [
        (n, 8) for n in (7, 5, 4, 3, 2, 1, 0)]
    second = [(size - 1 - n, 8) for n in range(7)] + [(8, size - 8 + n) for n in range(8)]
    for row, column in first + second + [(size - 8, 8)]:
        grid[row][column] = True

    # Two columns at a time, up and down
    stream = "".join(format(word, "08b") for word in code)
    places, column, up = [], size - 1, True
    while column > 0:
        column -= column == 6
        for n in range(size):
            row = size - 1 - n if up else n
            places += [(row, x) for x in (column, column - 1) if grid[row][x] is None]
        column, up = column - 2, not up
    masks = (lambda y, x: (y + x) % 2, lambda y, x: y % 2, lambda y, x: x % 3,
             lambda y, x: (y + x) % 3, lambda y, x: (y // 2 + x // 3) % 2,
             lambda y, x: y * x % 2 + y * x % 3, lambda y, x: (y * x % 2 + y * x % 3) % 2,
             lambda y, x: ((y + x) % 2 + y * x % 3) % 2)
    best = None
    for number, mask in enumerate(masks):
        rows = [list(row) for row in grid]
        for n, (y, x) in enumerate(places):
            rows[y][x] = (n < len(stream) and stream[n] == "1") != (mask(y, x) == 0)
        form = value = (1 << 3 | number) << 10
        for n in range(4, -1, -1):
            if value >> (n + 10) & 1:
                value ^= 0x537 << n
        form = (form | value) ^ 0x5412
        for spots in (first, second):
            for n, (y, x) in enumerate(spots):
                rows[y][x] = bool(form >> (14 - n) & 1)
        score = 0
        for lines in (rows, list(zip(*rows))):
            for line in lines:
                signs = "".join("01"[dark] for dark in line)
                score += sum(len(run) - 2 for run in re.findall("0{5,}|1{5,}", signs))
                score += 40 * sum(signs.startswith(("10111010000", "00001011101"), n)
                                  for n in range(size - 10))
        score += 3 * sum(rows[y][x] == rows[y][x + 1] == rows[y + 1][x] == rows[y + 1][x + 1]
                         for y in range(size - 1) for x in range(size - 1))
        score += 10 * (abs(200 * sum(map(sum, rows)) // size ** 2 - 100) // 10)
        if best is None or score < best[0]:
            best = score, rows
    return best[1]


def merged(rows):
    """Rectangles that cover all dark points, as few as easily possible."""
    found, open_runs = [], {}
    for y, row in enumerate(rows + [[]]):
        runs, x = set(), 0
        while x < len(row):
            start = x
            while x < len(row) and row[x]:
                x += 1
            if x > start:
                runs.add((start, x - 1))
            x += 1
        for run in [r for r in open_runs if r not in runs]:
            found.append((run[0], open_runs.pop(run), run[1], y - 1))
        for run in runs:
            open_runs.setdefault(run, y)
    return sorted(found, key=lambda rect: (rect[1], rect[0]))


def network_info():
    address = tr("no connection")
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        probe.connect(("10.255.255.255", 1))
        address = probe.getsockname()[0]
    except OSError:
        pass
    finally:
        probe.close()
    wifi = tr("not used")
    try:
        with open("/proc/net/wireless") as f:
            for line in f.readlines()[2:]:
                level = float(line.split()[3])
                word = (tr("strong") if level > -60 else
                        tr("good") if level > -70 else tr("weak"))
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
    return name or tr("Part")


def parse_color(text):
    match = re.match(r"#?([0-9a-fA-F]{6})", text or "")
    if not match:
        return None
    value = int(match.group(1), 16)
    return value >> 16, value >> 8 & 255, value & 255


BUILD = build_number()  # as it was when Klipper started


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
        self.path = self.stamp = self.count = None  # rows of the file list


class Screen:
    def __init__(self, kind, title, icon, rows=(), lines=()):
        self.kind, self.title, self.icon = kind, title, icon
        self.rows, self.lines = list(rows), list(lines)
        self.sel = self.top = 0
        self.edit = None
        self.path = None
        self.created = 0.
        self.tick = None
        self.scrub = None
        self.page = 0
        self.card = False
        self.moved = 0.
        self.facts = self.part = self.previous = None
        self.badge = self.head = self.sub = None  # of a question or message
        self.tiles = None  # returns up to three (name, value)
        self.help = False  # a QR code with the way to the help
        self.codes = ()
        self.warn = False  # the first line in yellow
        self.swing = None  # temperatures while a heater is tuned
        self.shown = None  # how far the bar is drawn, on its way to `part`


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


def without_comments(code):
    return re.sub(r"\{#.*?#\}|;[^\n]*", "", code, flags=re.S)


def plan_start(lines, macros):
    """What happens before a print: steps and final temperatures.

    macros: G-code of the printer's macros by upper case name.
    """
    # Without comments: a step that is switched off with a ; does not count
    lines = without_comments("\n".join(lines)).splitlines()
    macros = {name: without_comments(code) for name, code in macros.items()}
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
    if re.search(r"^_*BED_MESH_CALIBRATE", whole, re.M):
        steps.append("mesh")
    elif re.search(r"^BED_MESH_PROFILE\b.*\bLOAD=", whole, re.M):
        steps.append("load")
    return steps, goals


class Swing:
    """What the screen shows while Klipper tunes a heater."""

    def __init__(self, goal, every):
        self.goal, self.every = goal, every  # one point every so many seconds
        self.values, self.first = [], 0
        self.now, self.close, self.left = 0., False, ""
        self.ticks = 0

    def add(self, value, peaks):
        """`peaks` of Klipper's ControlAutoTune: (temperature, time), 12 are needed."""
        self.now, self.close = value, self.close or len(peaks) > 1
        if self.ticks % self.every == 0:
            self.values.append(value)
        self.ticks += 1
        self.left = ""
        if len(peaks) > 3:
            period = peaks[-1][1] - peaks[-3][1]
            left = max(0., 12 - len(peaks)) * period / 2.
            self.left = tr("About %d min") % round(left / 60.) if left >= 60 else (
                tr("Less than 1 min"))


class Popups:
    """Which message to show for a few seconds, however many arrive."""

    SECONDS, NEXT = 5., 1.5  # how long, and at least before another one
    RUN, REST = 12., 15.  # after so long without a gap, leave the screen alone
    KEEP = 600.  # wait so long until the user is back from a menu

    def __init__(self):
        self.text, self.waiting = None, None
        self.since = self.begin = self.rest = 0.
        self.seen = {}

    def add(self, now, text):
        text = " ".join((text or "").split())
        if not text or text.startswith("//") or "action:" in text:
            return
        # "Layer 7 of 90" counts up: only the first one is news
        shape = re.sub(r"\d+", "#", text)
        known = now - self.seen.get(shape, -1e9) < (600. if "#" in shape else 30.)
        self.seen = {key: when for key, when in self.seen.items() if now - when < 600.}
        self.seen[shape] = now
        if not known:
            self.waiting = text, now

    def ready(self, now):
        """There is something to show right now."""
        return self.text is not None or self.waiting is not None and now >= self.rest

    def dismiss(self):
        self.text = self.waiting = None

    def show(self, now):
        """The text for a screen with room for it, or None."""
        if self.waiting and now - self.waiting[1] > self.KEEP:
            self.waiting = None
        if self.text is not None and now - self.since >= self.SECONDS:
            self.text = None
            if now - self.begin >= self.RUN:
                self.rest = now + self.REST
        if self.waiting and self.text is None and now >= self.rest:
            self.begin = now
        elif not (self.waiting and self.text is not None
                  and now - self.since >= self.NEXT and now - self.begin < self.RUN):
            return self.text
        (self.text, _), self.waiting, self.since = self.waiting, None, now
        return self.text


class Beeper:
    """Switches the beeper on and off without a planned time.

    Klipper's own pins are planned ahead, and a command that arrives too late
    stops the print with "Timer too close". These commands work whenever they
    arrive, in the worst case a beep is a little longer.
    """

    def __init__(self, printer, pin):
        self.reactor = printer.get_reactor()
        params = printer.lookup_object("pins").lookup_pin(pin, can_invert=True)
        self.mcu, self.invert = params["chip"], int(params["invert"])
        self.oid, self.command = self.mcu.create_oid(), None
        self.until = 0.
        self.mcu.add_config_cmd(
            "config_digital_out oid=%d pin=%s value=%d default_value=%d max_duration=0"
            % (self.oid, params["pin"], self.invert, self.invert))
        self.mcu.add_config_cmd("update_digital_out oid=%d value=%d"
                                % (self.oid, self.invert), on_restart=True)
        self.mcu.register_config_callback(self._build)

    def _build(self):
        self.command = self.mcu.lookup_command(
            "update_digital_out oid=%c value=%c", cq=self.mcu.alloc_command_queue())

    def play(self, lengths, wait=True):
        """Play after the sound before it, or not at all if that still runs."""
        now = self.reactor.monotonic()
        if self.command is None or now < self.until and not wait or self.until > now + 3.:
            return
        when = max(now, self.until + .1) if now < self.until else now
        for index, length in enumerate(tuple(lengths) + (0,)):
            clock = self.mcu.print_time_to_clock(self.mcu.estimated_print_time(when))
            on = index % 2 == 0 and length > 0
            self.command.send([self.oid, int(on) ^ self.invert],
                              minclock=clock, reqclock=clock)
            self.until = when
            when += length / 1000.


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

    def leveling(self, now, finished):
        if "mesh" not in self.steps:
            self.steps.append("mesh")
        self.active.setdefault("mesh", now)
        if finished:
            self.done.setdefault("mesh", now)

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
# Set by the emergency stop. A restart from the screen keeps loaded modules, so
# the next start knows why it happened
STOPPED = False


def report_presses(keys):
    """Let the knob also say when it is pressed and released."""
    original = getattr(keys, "click_callback", None)
    if original is None or getattr(keys, "reports_presses", False):
        return

    def click_callback(self, eventtime, state):
        self.callback("press" if state else "release", eventtime)
        original(self, eventtime, state)
    keys.click_callback, keys.reports_presses = click_callback, True


class E3v3seUI(e3v3se_display.E3v3seDisplay):
    # Sizes that differ between the layouts
    LAYOUT, W, H, COLS, ROWS = "upright", 240, 320, 28, 8
    message_commands = None
    NAME_Y, ASK_Y = 228, 56
    PLOT, MESH = (8, 42, 224, 122), (16, 40, 24, 192)  # x, y, ...
    # The print screens: a card with the model, texts and a row of tiles
    STAGE_W, STAGE_H = 240, 164
    INFO, ROW = (6, 162, 228, 72), (6, 238, 228, 76)
    HEAT, HEAT_COLUMNS, HEAT_X = (6, 6, 228, 228), 88, 46
    SAVER_Y = 108
    # The card of the file list, and the rows beside or below it
    CARD, CARD_ROWS = (6, 38, 228, 110), (6, 152, 5)

    def __init__(self, config):
        report_presses(e3v3se_display.E3V3SEMenuKeys)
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
        self.exact = collections.deque(maxlen=40)  # what the heaters really do
        self.ticks = 0
        self.save_z = None
        self.filament_heat = False
        self.gate = None
        self.paused_at = None
        self.marquee = 0
        self.presets = [
            (name, config.getintlist("preheat_" + name, default, count=2))
            for name, default in MATERIALS]
        for option in config.get_prefix_options("preheat_"):
            name = option[8:]
            if name not in dict(MATERIALS):
                self.presets.append((name.replace("_", " "), config.getintlist(
                    option, count=2)))
        self.settings = {"language": config.get("ui_language", "en"), "sort": "time", "close": 0, "dim": self.dim_after,
                         "clock": self.screensaver, "left": True, "popups": True,
                         "sounds": "all",
                         "moves": config.getboolean("animations", True)}
        self.changed = {}
        self._read_settings()
        set_language(self.settings["language"])
        self.probing = False
        self.lcd = PacedLCD(self.serial_bridge, self.reactor, self._flush)
        self.serial_bridge.register_callback(self._display_answer)
        # The mainboard passes the answers of the display on every 2 ms, not 200
        serial_bridge.QUERY_TIME = .002
        self.lcd.screen_width, self.lcd.screen_height = self.W, self.H
        self.lcd.fast = config.getboolean("fast_drawing", True)
        self.screen = Screen("home", "main", "home")
        self.last_input = 0.
        self.drawn = {}
        self.message = None
        self.progress = 0
        self.subdir = ""
        self.z_target = None
        self.z_busy = False
        self.homing = False
        self.started = self.shown_once = False
        self.intro = None  # when the tiles began to appear, only after a start
        self.answer = None  # what the display says, only while it is measured
        self.answers = []
        self.thumbs = collections.OrderedDict()
        self.thumb_jobs = set()
        self.stamps = collections.OrderedDict()  # what each file was when read
        self.briefs = collections.OrderedDict()
        self.brief_job = None
        self.last_print = None
        self.last_due, self.last_busy = 0., False
        self.movie = (None, None)
        self.clocks = collections.OrderedDict()
        self.movie_job = self.movie_part = None
        self.movie_options = [str(v) for v in (
            config.getfloat("model_zoom", 0., minval=0.),) + tuple(
                config.getintlist("bed_size", travel_size(config), count=2))
                + (self.STAGE_W, self.STAGE_H)]
        self.canvas = None
        self.spool = None
        self.spool_due = 0.
        self.spool_busy = False
        self.moonraker = config.get("moonraker_url", "http://127.0.0.1:7125")
        self.start = None
        self.stopping = False
        self.hold = None  # [3, 2 or 1] while the knob is held for a stop
        self.popups = Popups()
        pin = config.get("beeper_pin", None)
        self.beeper = Beeper(self.printer, pin) if pin else None
        self.homed_at = []
        self.home_command = self.level_command = None
        self.printer.register_event_handler("homing:homing_move_end",
                                            lambda move: self._tap())
        self.gcode.register_command("SCREEN_COMMAND_TEST", self.cmd_COMMAND_TEST,
                                    desc="Try rarely used display commands")
        self.gcode.register_command("SCREEN_TIMING", self.cmd_TIMING,
                                    desc="Let the display measure its own speed")
        self.gcode.register_command("SCREEN_SPEED_TEST", self.cmd_SPEED_TEST,
                                    desc="Compare the fast fill with the normal one")
        self.gcode.register_command("SCREEN_IMAGE_TEST", self.cmd_IMAGE_TEST,
                                    desc="Draw a grey PGM picture and measure it")
        self.gcode.register_command("SCREEN_LINK_TEST", self.cmd_LINK_TEST,
                                    desc="Look for errors on the way to the display")
        self.gcode.register_command("SCREEN_FONT_TEST", self.cmd_FONT_TEST,
                                    desc="Show the new fonts of the display file")
        self.gcode.register_command("SCREEN_ROTATE_TEST", self.cmd_ROTATE_TEST,
                                    desc="Try to rotate the display")

        if self.beeper:
            self.gcode.register_command("SCREEN_SOUND_TEST", self.cmd_SOUND_TEST,
                                        desc="Play all sounds of the screen")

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
                    self.show_popup(error, badge="error")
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

    def _stamp(self, path):
        """Time and size of a file, to see when it is replaced."""
        try:
            root = self.printer.lookup_object("virtual_sdcard").sdcard_dirname
            info = os.stat(os.path.join(root, path))
            return info.st_mtime_ns, info.st_size
        except Exception:
            return None

    def _check_file(self, path):
        """Forget what was read from a file that was uploaded again."""
        if not path:
            return
        stamp = self._stamp(path)
        old = self.stamps.pop(path, None)
        self.stamps[path] = stamp
        while len(self.stamps) > 50:
            self.stamps.popitem(last=False)
        if old is None or old == stamp:
            return
        self.thumbs.pop(path, None)
        self.clocks.pop(path, None)
        self.estimates.pop(path, None)
        if self.movie[0] == path:
            self.movie = (None, None)
        if self.canvas and self.canvas[0] == path:
            self.canvas = None
        root = self.printer.lookup_object("virtual_sdcard").sdcard_dirname
        if self.gate is not None and self.gate.path == os.path.join(root, path):
            self.gate.targets = {}

    def _thumb(self, path):
        if not path:
            return None
        self._check_file(path)
        if path in self.thumbs:
            return self.thumbs[path]
        if path in self.thumb_jobs:
            return None
        self.thumb_jobs.add(path)
        root = self.printer.lookup_object("virtual_sdcard").sdcard_dirname

        stamp = self.stamps.get(path)

        def done(thumb):
            self.thumb_jobs.discard(path)
            if self._stamp(path) != stamp:
                self.refresh()  # changed while it was read: read it again
                return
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
        self._check_file(path)
        if self.movie[0] == path:
            return self.movie[1]
        if self.movie_job is None:
            self.movie_job = path
            root = self.printer.lookup_object("virtual_sdcard").sdcard_dirname
            stamp = self.stamps.get(path)

            def done(movie):
                self.movie_job = self.movie_part = None
                if self._stamp(path) != stamp:
                    self.refresh()  # changed while it was read: read it again
                    return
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

    def _poll_last(self):
        """Ask Moonraker once what was printed last."""
        if self.last_print or self.last_busy or self._now() < self.last_due:
            return
        self.last_busy = True

        def done(jobs):
            self.last_busy, self.last_due = False, self._now() + 60
            if jobs is not None:
                self.last_due = float("inf")
                if jobs and not self.last_print:
                    self.last_print = jobs[0].get("filename")
                    self.refresh()
        self._background(lambda: self._fetch(
            "/server/history/list?limit=1&order=desc")["jobs"], done)

    def _spool_left(self):
        if not self.spool or self.spool["left"] is None:
            return ""
        return "%d g" % self.spool["left"]

    def _heater_max(self, name, margin, fallback):
        try:
            obj = self.printer.lookup_object(name)
            heater = obj.get_heater() if hasattr(obj, "get_heater") else obj.heater
            return int(heater.max_temp - margin)
        except Exception:
            return fallback

    # ---- building blocks ----

    def show(self, screen):
        """Keep the model when the next screen shows the same one."""
        old, self.screen = self.screen, screen
        screen.created = self._now()
        self.lcd.plain = False
        if (old is not screen and self._has_stage(old) and self._has_stage(screen)
                and old.path == screen.path and self.canvas):
            pass  # each part of the screen replaces only what changes
        else:
            self.drawn, self.canvas = {}, None
            self.lcd.clear()
            if screen.kind == "home" and not self.shown_once:
                self._clear_around_tiles()
                if self.settings["moves"]:
                    # Empty like in the start-up picture, whatever was there
                    self.intro = self._now()
                    for name, x, y in TILES[self.LAYOUT][1:]:
                        self._box(x, y, *(SIZES[self.LAYOUT][name] + (PANEL,)))
            else:
                self.lcd.draw_rectangle(1, BLACK, 0, 0, self.W - 1, self.H - 1)
            self.shown_once = True
        self.lcd.redraw()

    def _clear_around_tiles(self):
        """The start-up picture has empty tiles in the same places: keep them."""
        tiles = [(x, y) + SIZES[self.LAYOUT][name] for name, x, y in TILES[self.LAYOUT]]
        lines = sorted({0, self.H} | {y for _, y, _, _ in tiles}
                       | {y + h for _, y, _, h in tiles})
        black = []
        for top, bottom in zip(lines, lines[1:]):
            left = 0
            for x, y, w, h in sorted(tiles):
                if y <= top and bottom <= y + h:
                    black.append((left, top, x - 1, bottom - 1))
                    left = x + w
            black.append((left, top, self.W - 1, bottom - 1))
        self._fill(BLACK, [rect for rect in black if rect[0] <= rect[2]])

    def refresh(self):
        self.lcd.redraw()

    def _has_stage(self, s):
        return s.kind in STAGES and not s.page

    def _mode(self, region, mode):
        """Clear a part of the print screen when something else goes there."""
        if self.drawn.get((region, "mode")) == mode:
            return
        x, y, w, h = self.INFO if region == "info" else self.ROW
        if (region, "mode") in self.drawn:
            self._fill(BLACK, [(x, y, x + w - 1, y + h - 1)])
        self.drawn = {key: value for key, value in self.drawn.items()
                      if not (isinstance(key, tuple) and key[0] == region)}
        self.drawn[region, "mode"] = mode

    def _image(self, name, x, y):
        lib, pic = IMAGES[name]
        self.lcd.draw_icon(True, lib, pic, x, y)

    def _text(self, x, y, text, color=WHITE, background=BLACK):
        """Text in equal cells, only the test pages use it."""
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

    def _print_text(self, x, y, text, font, color=WHITE, back=BLACK):
        """`back` None keeps what is there. A command holds up to 36 letters."""
        text = ui_text(text)
        while text:
            self.lcd.draw_string(back is not None, FONTS[font][0], color, back or 0,
                                 x, y, font_codes(text[:36]))
            x += raw_width(text[:36], font)
            text = text[36:]

    def _label(self, key, x, y, width, text, font="text", color=WHITE, back=BLACK,
               align="left"):
        """One line of text that replaces what was there before."""
        text = fit(text, font, width)
        old = self.drawn.get(key)

        def draw():
            size = text_width(text, font)
            left = {"left": x, "right": x + width - size,
                    "center": x + (width - size) // 2}[align]
            height = FONTS[font][1]
            if old is not None:
                # Only what the new text does not cover, so nothing blinks
                before, after = old[4]
                for a, b in ((before, left - 1), (left + size, after)):
                    if a <= b:
                        self.lcd.draw_rectangle(1, back, a, y, b, y + height - 1)
            self._print_text(left, y, text, font, color, back)
            self.drawn[key] = (text, font, color, back, (left, left + size - 1))
        if old is None or old[:4] != (text, font, color, back):
            draw()

    def _fill(self, color, rects):
        """Rectangles of one color at once, wide ones in two parts."""
        parts = []
        for x0, y0, x1, y1 in rects:
            if x1 - x0 > 250:
                parts += [(x0, y0, 199, y1), (200, y0, x1, y1)]
            else:
                parts.append((x0, y0, x1, y1))
        if self.lcd.fast:
            self.lcd.fast_fill(color, [part for part in parts if is_near(part)])
            parts = [part for part in parts if not is_near(part)]
        for n, part in enumerate(parts):
            if n:  # the color is still set
                self.lcd.raw(self.lcd.cmd_fill_rectangle, *part)
            else:
                self.lcd.draw_rectangle(1, color, *part)

    def _box(self, x, y, w, h, color):
        """A rectangle with round corners."""
        self._fill(color, [(x + a, y + b, x + w - 1 - a, y + h - 1 - b)
                           for a, b in ((0, 6), (1, 3), (2, 2), (3, 1), (5, 0))])

    def _bar(self, key, x, y, width, part, track=PANEL):
        """A progress bar with round ends, 8 high. Growing, it never blinks."""
        size, old = max(8, int(width * min(1., part))), self.drawn.get(key)
        if size == old:
            return
        self.drawn[key] = size
        for color, length in ((track, width), (ORANGE, size)):
            if color == ORANGE or old is None or size < old:
                self._fill(color, [(x + a, y + b, x + length - 1 - a, y + 7 - b)
                                   for a, b in ((2, 0), (1, 1), (0, 2))])

    def _buttons(self, labels, sel, off=()):
        """Up to three buttons along the lower edge."""
        gap, y = 7, self.H - 44
        if self.drawn.get("buttons", len(labels)) != len(labels):
            self._fill(BLACK, [(8, y, self.W - 9, y + 35)])
            for n in range(3):
                self.drawn.pop(("button", n), None)
        self.drawn["buttons"] = len(labels)
        width = (self.W - 16 - gap * (len(labels) - 1)) // max(1, len(labels))
        # All of them in the same size
        font = "text" if all(text_width(label, "text") <= width - 10
                             for label in labels) else "small"
        for n, label in enumerate(labels):
            on = n == sel
            x = 8 + n * (width + gap)
            back = ORANGE if on else PANEL
            color = BLACK if on else GREY if n in off else WHITE

            def draw(x=x, back=back, color=color, font=font, label=label):
                self._box(x, y, width, 36, back)
                text = fit(label, font, width - 6)
                self._print_text(x + (width - text_width(text, font)) // 2,
                                 y + (36 - FONTS[font][1]) // 2, text, font,
                                 color, back)
            self._put(("button", n), (label, on, n in off, font), draw)

    def _facts(self, facts, x, y, width, step=27, font="text"):
        """Names on the left, values on the right."""
        for n, (name, value) in enumerate(facts):
            size = text_width(name, font)
            self._label(("name", x, n), x, y + step * n, size, name, font, GREY)
            self._label(("value", x, n), x + size + 6, y + step * n,
                        width - size - 6, value, font, align="right")

    def _flush(self):
        if not self.started or self.checkkey == self.IconFinder:
            return
        s = self.screen
        if s.kind in ("rotate", "link", "commands", "speed"):
            return
        if self.hold:
            self._put("hold", self.hold[0], self._draw_hold)
            return
        if s.kind in ("view", "print"):
            s.title = "paused" if self.pd.status == "paused" else "printing"
        getattr(self, "_draw_" + s.kind)(s)

    def _draw_top(self, title):
        """Title on the left; temperatures and clock small on the right."""
        x = self.W - 12
        clock, title = time.strftime("%H:%M"), tr(TITLES.get(title, title))
        heat = self._heaters()
        places = [("clock", clock, text_width("00:00", "small"), GREY)]
        for step in ("bed", "nozzle"):
            value, target = heat[step]
            warming = target > 0 and value < target - 2
            text = "%d\u00b0" % value
            places.append((step, text, text_width(
                "00\u00b0" if step == "bed" else "000\u00b0", "small"),
                WHITE if warming else GREY))
        if x - sum(p[2] + 12 for p in places) < 12 + text_width(title, "title"):
            del places[0]  # a long title in the upright layout
        for key, text, width, color in places:
            x -= width
            self._label(("top", key), x - 10, 13, width + 10, text, "small", color,
                        align="right")
            x -= 12
        self._label(("top", "title"), 12, 7, x - 12, title, "title")

    # ---- main screen and lists ----

    def _draw_home(self, s):
        """Six stored tiles. A turn of the knob repaints two and the name."""
        self._draw_top("main" if self.W > 240 else "Ender-3")
        tiles = TILES[self.LAYOUT]
        count = len(tiles)
        if self.intro is not None:
            # After a start they appear one after the other
            count = 1 + int((self._now() - self.intro) / INTRO_STEP)
            if count >= len(tiles):
                self.intro = None
            elif self.drawn.get("intro") != count:
                self.drawn["intro"] = count
                self._again(self.intro + count * INTRO_STEP + .002 - self._now())
        for n, (name, x, y) in enumerate(tiles[:count]):
            kind = "pick_" if n == s.sel else "tile_"
            self._put(("tile", n), kind, lambda k=kind + name, x=x, y=y:
                      self._image(k, x, y))
        text = self.popups.show(self._now()) if self.intro is None else None
        area = 6, self.NAME_Y, self.W - 12, 70
        if text:
            self.drawn.pop("name", None)
            self.drawn.pop("note", None)
            self._popup("popup", area, text)
            return
        if self.drawn.pop("popup", None):
            self._fill(BLACK, [(6, area[1], self.W - 7, area[1] + 69)])
        name = tiles[s.sel][0]
        self._label("name", 14, self.NAME_Y, self.W - 28, tr(name.capitalize()), "large")
        self._label("note", 14, self.NAME_Y + 36, self.W - 28,
                    self._home_note(name), "small", GREY)

    def _home_note(self, name):
        message = self._message_text()
        if message:
            return message
        if name == "print":
            busy = self.pd.nozzleIsHeating() or self.pd.bedIsHeating()
            return (tr("Heating") if busy else tr("Last: %s") % self._job_name(
                self.last_print)
                    if self.last_print else tr("Ready"))
        if name == "filament" and self.spool:
            left = self._spool_left()
            return ", ".join(t for t in (" ".join(t for t in (
                self.spool["material"], self.spool["name"]) if t),
                left and tr("%s left") % left) if t)
        return {"preheat": ", ".join(material_name(n) for n, _ in self.presets),
                "filament": tr("Change, load, unload"),
                "control": tr("Move, heat, calibrate"),
                "settings": tr("Z offset, screen, info"),
                "macros": ", ".join(m["label"] for m in self.custom_macros[:3])
                or tr("No macros yet")}[name]

    def _draw_menu(self, s):
        if s.facts is not None:
            self._draw_top(s.title)
            self._facts(s.facts[:7 if self.W > 240 else 10], 14, 43, self.W - 28)
        elif s.swing is not None:
            self._draw_tuning(s)
        elif s.lines or s.title == "wait":
            self._draw_question(s)
        else:
            self._draw_top(s.title)
            self._draw_rows(s)

    def _badge(self, name, x, y):
        color, levels = BADGES[name]
        color = color or self.accent
        for part, text in zip((3, 2, 1), levels):
            data = bytes.fromhex(text)
            self._fill(rgb(*[v * part // 3 for v in color]), [
                (x + data[n], y + data[n + 1], x + data[n + 2], y + data[n + 3])
                for n in range(0, len(data), 4)])

    def _qr(self, key, text, x, y, size, scale):
        """The code in the middle of a white card. Phones need the white around it."""
        def draw():
            rows = qr_code(text)
            self._box(x, y, size, size, WHITE)
            edge = (size - len(rows) * scale) // 2
            self._fill(BLACK, [(x + edge + a * scale, y + edge + b * scale,
                                x + edge + (c + 1) * scale - 1,
                                y + edge + (d + 1) * scale - 1)
                               for a, b, c, d in merged(rows)])
        self._put(key, (text, x, y), draw)

    def _draw_qr(self, s):
        head, text, note = s.codes[s.sel]
        wide, size = self.W > 240, 196
        x, y = (10, 22) if wide else (22, 14)
        scale = (size - 20) // len(qr_code(text))
        self._qr("qr", text, x, y, size, scale)
        left, top, width = (214, 26, self.W - 220) if wide else (16, 218, self.W - 32)
        align = "left" if wide else "center"
        font = "text" if text_width(head, "text") <= width else "small"
        self._label("head", left, top, width, head, font, align=align)
        lines = [part for line in note.split("\n") for part in wrap(line, "small", width)]
        if len(s.codes) > 1:
            lines += [""] * wide + wrap(tr("Turn: %s") % s.codes[1 - s.sel][0], "small", width)
        for n in range(9 if wide else 4):
            self._label(("note", n), left, top + 26 + 18 * n, width,
                        lines[n] if n < len(lines) else "", "small", GREY, align=align)

    def _header(self, badge, title, sub=""):
        """Sign, title and a small line below it. Returns where the rest begins."""
        x, y = 14, 10 if self.W > 240 else 16
        if self._put("badge", badge, lambda: self._fill(BLACK, [(x, y, x + 35, y + 35)])):
            self._badge(badge, x, y)
        left, width = x + 48, self.W - x - 54
        font = next((f for f in ("title", "text") if text_width(title, f) <= width),
                    "small")
        middle = y + (10 if sub else 18)
        if self._put("head", bool(sub), lambda: self._fill(
                BLACK, [(left, y - 4, self.W - 1, y + 40)])):
            self.drawn.pop("ask", None)
            self.drawn.pop("sub", None)
        self._label("ask", left, middle - FONTS[font][1] // 2, width, title, font)
        if sub:
            self._label("sub", left, y + 21, width, sub, "small", GREY)
        return y + 46

    def _fact_tiles(self, facts, y):
        """Up to three numbers next to each other, 46 high."""
        size = (self.W - 12 - 4 * (len(facts) - 1)) // max(1, len(facts))
        for n, (name, value) in enumerate(facts):
            x = 6 + n * (size + 4)
            self._put(("fact", n), (len(facts), y), lambda x=x: self._box(
                x, y, size, 46, PANEL))
            self._label(("fact", n, "value"), x + 3, y + 3, size - 6, value, "text",
                        WHITE, PANEL, "center")
            self._label(("fact", n, "name"), x + 3, y + 25, size - 6, name, "small",
                        GREY, PANEL, "center")

    def _part_bar(self, s, x, y, width):
        """The bar glides to its new length."""
        if s.shown is None or not self.settings["moves"]:
            s.shown = s.part
        elif s.shown != s.part:
            s.shown += (s.part - s.shown) * .3
            if abs(s.part - s.shown) * width < 1.5:
                s.shown = s.part
            else:
                self._again(.05)
        self._bar("part", x, y, width, s.shown)

    def _draw_question(self, s):
        """A sign and a title, numbers that help, a few lines and buttons."""
        lines = list(s.lines)
        title = tr(s.head or TITLES.get(s.title, s.title))
        if s.title == "wait" and lines:
            title = lines.pop(0).rstrip(".")
        x, width = 16, self.W - 32
        y = self._header(s.badge or BADGE_OF.get(s.title, "info"), title, s.sub or "")
        tiles = s.tiles() if s.tiles else ()
        if tiles:
            self._fact_tiles(tiles, y)
            y += 52
        y += 4
        bottom = self.H - (48 if s.rows else 8)

        def wrapped():
            return [part for line in lines if line for part in wrap(line, "text", width)]
        rows = wrapped()
        if s.help and not tiles:
            # Beside or below the text, if that leaves enough room
            wide, full, size = self.W > 240, width, 136
            if wide:
                width -= size + 6
                rows = wrapped()
            if len(rows) * 22 <= bottom - y - (0 if wide else size):
                self._qr("qr", HELP, self.W - 8 - size if wide else (self.W - size) // 2,
                         bottom - size, size, 4)
            else:
                width = full
                rows = wrapped()
        room = (bottom - y) // 22
        for n, line in enumerate(rows[:room]):
            self._label(("line", n), x, y + 22 * n, width, line, "text",
                        YELLOW if s.warn and n == 0 else LIGHT)
        for n in range(len(rows), 8):
            if self.drawn.get(("line", n), ("",))[0]:
                self._label(("line", n), x, y + 22 * n, width, "", "text", LIGHT)
        if s.part is not None:
            # The same place in every step
            y += 22 * max(len(rows), 4 if self.W == 240 else 3) + 14
            before = self.drawn.get("part y", y)
            if before != y:  # a longer text needs the place
                self._fill(BLACK, [(x, before, x + width - 1, before + 7)])
                del self.drawn["part"]
                for n, line in enumerate(rows[:room]):
                    self.drawn.pop(("line", n), None)
                self._again(0.)
            self.drawn["part y"] = y
            self._part_bar(s, x, y, width)
        if s.rows or "buttons" in self.drawn:
            self._buttons([self._row_text(row) for row in s.rows], s.sel)

    def _draw_tuning(self, s):
        """The temperature swings around the goal while Klipper tunes a heater.

        The graph grows to the right, so only the newest point is drawn. First it
        shows the whole way up, then the swings in large.
        """
        t, wide = s.swing, self.W > 240
        y = self._header("heat", tr("Heater tuning"), s.sub) + 4
        high = 108 if wide else 150
        x, w, left = 6, self.W - 12, 46
        columns = (x + w - 8 - left) // 2
        while len(t.values) - t.first > columns:
            t.first += columns // 2
        low, top = (t.goal - 15, t.goal + 15) if t.close else (0, t.goal + 20)
        marks = ((t.goal - 10, t.goal, t.goal + 10) if t.close else
                 (100, 200) if t.goal > 120 else (50, t.goal))
        marks = [v for v in marks if v <= top - 5]

        def y_of(value):
            share = max(0., min(1., (value - low) / float(top - low)))
            return y + high - 9 - int((high - 18) * share)

        def card():
            self.drawn = {key: value for key, value in self.drawn.items()
                          if not (isinstance(key, tuple) and key[0] in ("swing", "mark"))}
            self._box(x, y, w, high, PANEL)
            for value in marks:
                self._fill(GREY if value == t.goal else TRACK, [
                    (left, y_of(value), left + 2 * columns - 1, y_of(value))])
        self._put("swings", (low, top, t.first), card)
        for n, value in enumerate(marks):
            self._label(("mark", n), x + 2, y_of(value) - 9, 34, "%d\u00b0" % value, "small",
                        GREY, PANEL, "right")
        rects = []
        for n in range(t.first, len(t.values)):
            if ("swing", n) in self.drawn:
                continue
            self.drawn["swing", n] = 1
            now, before = t.values[n], t.values[max(t.first, n - 1)]
            if max(now, before) >= low:
                a, b = sorted((y_of(now), y_of(before)))
                column = left + 2 * (n - t.first)
                rects.append((column, a - 1, column + 1, b))
        if rects:
            self._fill(ORANGE, rects)
        y += high + 6
        self._label("heat", 16, y, 80, "%d\u00b0" % t.now, "title")
        self._label("time", 100, y + 4, self.W - 116, t.left, "small", LIGHT,
                    align="right")
        self.drawn["part y"] = y + 34
        self._part_bar(s, 16, y + 34, self.W - 32)

    def _row_text(self, row):
        return tr(LABELS.get(row.label, row.label)) if row.label else row.text

    def _row_area(self, s):
        """Left edge, first line and number of the rows of a list."""
        return self.CARD_ROWS if s.card else (6, ROW_Y, self.ROWS)

    def _draw_rows(self, s):
        left, first, visible = self._row_area(s)
        if s.card:
            self._draw_preview(s)
        # Long names take the display 50 ms each, so turn a page at the edge
        # instead of moving all rows with every step. One old row stays.
        if s.sel < s.top:
            s.top = max(0, s.sel - visible + 2)
        elif s.sel >= s.top + visible:
            s.top = min(s.sel - 1, len(s.rows) - visible)
        # Fills are fast and text is slow: first remove what is old at once
        turned = self.drawn.get("page", s.top) != s.top
        self.drawn["page"] = s.top
        if turned:
            self._fill(BLACK, [(left, first, self.W - 7, min(
                self.H, first + ROW_H * visible) - 1)])
            self.drawn.pop("frame", None)
        for slot in range(visible):
            old = self.drawn.get(("row", slot))
            if turned or old and old[0][1] and s.edit is None:
                for key in ("row", "text", "value"):
                    self.drawn.pop((key, slot), None)
                if not turned:
                    y = first + ROW_H * slot
                    self._fill(BLACK, [(left, y, self.W - 7, y + 31)])
        # Only the frame moves with the knob, it does not touch any text
        frame = None if s.edit is not None else first + ROW_H * (s.sel - s.top)
        frame = frame and (frame, frame)
        old = self.drawn.get("frame")
        if old != frame:
            if self.settings["moves"] and old and frame and old[0] == old[1]:
                # First it stretches to the new row, then the other end follows.
                # Its edges stop only between rows, so no text is touched
                frame = min(old[0], frame[0]), max(old[0], frame[0])
                self._again(.05)
            if frame:
                self._fill(ORANGE, self._frame(*frame))
            if old:
                self._fill(BLACK, self._frame_rest(old, frame)
                           if frame else self._frame(*old))
            self.drawn["frame"] = frame
        for slot in range(visible):
            index = s.top + slot
            y = first + ROW_H * slot
            if index >= len(s.rows):
                if self.drawn.pop(("row", slot), None):
                    self.lcd.draw_rectangle(1, BLACK, left, y, self.W - 7, y + 31)
                continue
            row = s.rows[index]
            on = index == s.sel
            editing = on and s.edit is not None
            self._draw_row(slot, y, index, row, on, editing,
                           self._row_value(s, index, editing))
        if len(s.rows) > visible:
            def scrollbar():
                size = ROW_H * visible - 1
                a = first + size * s.top // len(s.rows)
                b = first + size * (s.top + visible) // len(s.rows)
                x = self.W - 4
                for color, y0, y1 in ((BLACK, first, a - 1), (LINE, a, b),
                                      (BLACK, b + 1, first + size)):
                    if y0 <= y1:
                        self.lcd.draw_rectangle(1, color, x, y0, x + 1, y1)
            self._put("scroll", s.top, scrollbar)

    def _row_value(self, s, index, editing=False):
        row = s.rows[index]
        if row.value is not None:
            return row.value.fmt % (s.edit if editing else row.value.get())
        if row.note:
            return row.note() if callable(row.note) else row.note
        return MORE if row.more else ""

    def _frame_rest(self, old, new):
        """What is left of an old frame after the new one has been drawn."""
        a, b, rest = self._row_area(self.screen)[0], self.W - 7, []
        (top, bottom), (y, end) = (old[0], old[1] + 31), (new[0], new[1] + 31)
        if top > end or bottom < y:
            return self._frame(*old)
        for edge, sign, start, before in ((top, 1, y, top < y),
                                          (bottom, -1, end, bottom > end)):
            if edge == start:
                continue
            low, high = sorted((edge, edge + 2 * sign))
            if not before:  # now in the middle of the new one
                rest.append((a + 3, low, b - 3, high))
                continue
            rest.append((a, low, b, high))
            low, high = sorted((edge, start - sign))
            rest += [(a, low, a + 2, high), (b - 2, low, b, high)]
            # Round corners where the sides went straight on
            low, high = sorted((start + sign, start + 2 * sign))
            rest += [(a, start, a + 2, start), (b - 2, start, b, start),
                     (a, low, a, high), (b, low, b, high)]
        return rest

    def _frame(self, y, last):
        """The parts of a frame with round corners around the rows from y to last."""
        a, b, end = self._row_area(self.screen)[0], self.W - 7, last + 31
        return [(a + 3, y, b - 3, y), (a + 1, y + 1, b - 1, y + 1),
                (a + 1, y + 2, b - 1, y + 2), (a, y + 3, a + 2, end - 3),
                (b - 2, y + 3, b, end - 3), (a + 1, end - 2, b - 1, end - 2),
                (a + 1, end - 1, b - 1, end - 1), (a + 3, end, b - 3, end)]

    def _draw_row(self, slot, y, index, row, on, editing, value):
        text = self._row_text(row)
        left = self._row_area(self.screen)[0]
        x = left + (12 if row.swatch is None else 34)
        right = self.W - 18
        size = text_width(value, "text") if value else 0
        room = right - x - (size + 10 if value else 0)
        back, color = (WHITE, BLACK) if editing else (BLACK, WHITE)
        key, look = ("row", slot), ((index, editing, text), row.swatch)
        old = self.drawn.get(key)
        if old != look:
            swatch = old is not None and (old[1], row.swatch) != (None, None)
            if editing:
                self._box(left, y, self.W - 6 - left, 32, back)
            elif swatch:
                self.lcd.draw_rectangle(1, BLACK, 18, y + 5, self.W - 18, y + 26)
            if row.swatch is not None:
                self._fill(WHITE, [(18, y + 8, 33, y + 23)])
                self._fill(row.swatch, [(19, y + 9, 32, y + 22)])
            if editing or swatch or old is None:
                self.drawn.pop(("text", slot), None)
                self.drawn.pop(("value", slot), None)
            elif not value and ("value", slot) in self.drawn:
                a, b = self.drawn.pop(("value", slot))[4]
                self.lcd.draw_rectangle(1, BLACK, a, y + 5, b, y + 26)
            self.drawn[key] = look
        if on and self.marquee > 3 and text_width(text, "text") > room:
            # A long name moves while it is selected, after a short moment
            text = ui_text(text) + "   "
            start = (self.marquee - 3) * 2 % len(text)
            text = cut(text[start:] + text[:start], "text", room)
        self._label(("text", slot), x, y + 5, room, text, "text", color, back)
        if value:
            self._label(("value", slot), right - max(size, 40), y + 5, max(size, 40),
                        value, "text", color if editing else GREY, back, "right")

    # ---- the card of the file list ----

    def _brief(self, row):
        """Small preview and facts of a file; None while they are read."""
        key = row.path, row.stamp
        if key in self.briefs:
            return self.briefs[key]
        if self.brief_job is None:
            self.brief_job = key
            root = self.printer.lookup_object("virtual_sdcard").sdcard_dirname

            def read():
                info = self._file_info(row.path)
                try:
                    return load_thumbnail(os.path.join(root, row.path),
                                          SMALL_THUMB, 3), info
                except Exception:
                    return None, info

            def done(result):
                self.brief_job = None
                self.briefs[key] = result or (None, {})
                while len(self.briefs) > 40:
                    self.briefs.popitem(last=False)
                self.refresh()
            self._background(read, done)
        return None

    def _draw_preview(self, s):
        """What is selected, as soon as the knob rests."""
        x, y, w, h = self.CARD
        row = s.rows[s.sel]
        what = (s.sel, row.path)
        if self.drawn.get("shows") != what:
            fresh = "shows" not in self.drawn
            if fresh or self.drawn["pictured"]:
                self.lcd.art.clear()
                self._box(x, y, w, h, PANEL)
                for key in ("fact", "note"):
                    self.drawn.pop(key, None)
            self.drawn.update(shows=what, pictured=False)
            s.moved = 0. if fresh else self._now()
            if not fresh:
                self._again(PREVIEW_WAIT + .01)
        if self.drawn["pictured"] or self._now() - s.moved < PREVIEW_WAIT:
            return
        wide = self.W > 240
        # The middle of the picture, and the lines of text
        cx, cy = (x + w // 2, y + 64) if wide else (x + 57, y + h // 2)
        tx, ty, tw = (x + 6, y + 132, w - 12) if wide else (x + 118, y + 34, w - 126)
        align = "center" if wide else "left"
        if row.path is None and not row.more:  # Back
            lines = wrap(tr("No model selected"), "small", w - 12)[:2]
            for n, text in enumerate(lines):
                key = ("fact", "note")[n]
                self._label(key, x + 6, y + h // 2 - 9 * len(lines) + 20 * n, w - 12, text,
                            "small", GREY, PANEL, "center")
            self.drawn["pictured"] = True
            return
        if row.path is None:
            title = tr("1 file") if row.count == 1 else tr("%d files") % row.count
            note = ""
            self._fill(rgb(*[GLASS[1]] * 3), [
                (cx - 32, cy - 24, cx - 6, cy - 16), (cx - 32, cy - 16, cx + 31, cy + 23)])
            self._fill(rgb(*[GLASS[2]] * 3), [(cx - 32, cy - 10, cx + 31, cy + 23)])
        else:
            brief = self._brief(row)
            if brief is None:
                return
            thumb, info = brief
            title = long_time(info["seconds"]) if info.get("seconds") else ""
            grams = info.get("grams", 0)
            note = " ".join(t for t in ("%d g" % round(grams) if grams >= .5 else "",
                                        info.get("type", "")) if t)
            if thumb:
                a, b = cx - thumb.width // 2, cy - thumb.height // 2
                self.lcd.art.extend(by_color(
                    (color, (a + x0, b + y0, a + x1, b + y1)) for color, (x0, y0, x1, y1)
                    in thumb.progress(0, thumb.height, 0, self._model_base())))
            else:
                self._label("empty", cx - 52, cy - 8, 104, tr("No preview"), "small", GREY,
                            PANEL, "center")
                self.drawn.pop("empty")
        self._label("fact", tx, ty, tw, title, "text", WHITE, PANEL, align)
        self._label("note", tx, ty + 24, tw, note, "small", GREY, PANEL, align)
        self.drawn["pictured"] = True

    # ---- the model ----

    def _draw_stage(self, path, live, scrub=None):
        """The solid model on a card, in color up to the current layer."""
        if "card" not in self.drawn:
            self._card()
        movie = self._movie(path)
        if movie:
            layer = -1
            if scrub is not None:
                layer = scrub
            elif not live:
                layer = len(movie.layers)
            elif self._printing_yet():
                layer = self._layer(movie)
            self._paint_model(movie, layer, movie.image(layer))
            return
        thumb = self._thumb(path) if movie is False or live else None
        if thumb:
            part = self.progress if live else 1.
            line = int(round(thumb.height * (1. - part)))
            last = self.canvas[1] if self.canvas and self.canvas[0] == path else None
            if line == last:
                return
            if last is None:
                self._clear_stage()
                rects = (thumb.progress(0, thumb.height, line, self._model_base())
                         if live else thumb.preview())
            else:
                rects = thumb.progress(min(line, last), max(line, last), line,
                                       self._model_base())
            self.canvas = (path, line)
            x, y = ((self.STAGE_W - thumb.width) // 2,
                    (self.STAGE_H - thumb.height) // 2)
            self.lcd.art.extend(by_color((color, (x + a, y + b, x + c, y + d))
                                         for color, (a, b, c, d) in rects))
        elif movie is False and path in self.thumbs:
            self._stage_hint(tr("No preview in this file"))
        else:
            self._draw_loading()

    def _clear_stage(self):
        self.lcd.art.clear()
        if self.drawn.pop("stage", None) or self.canvas or "card" not in self.drawn:
            self._card()
        self.drawn = {key: value for key, value in self.drawn.items()
                      if key not in (("hint", 0), ("hint", 1), "cube", "percent")}

    def _card(self):
        self._box(6, 6, self.STAGE_W - 12, self.STAGE_H - 12, PANEL)
        self.drawn["card"] = 1

    def _stage_hint(self, text):
        lines = wrap(text, "small", self.STAGE_W - 24)[:2]
        for n, line in enumerate(lines):
            self._label(("hint", n), 12, self.STAGE_H - 12 - 18 * (len(lines) - n),
                        self.STAGE_W - 24, line, "small", GREY, PANEL, "center")
        self.drawn["stage"] = 1

    def _paint_model(self, movie, key, image):
        colors = model_palette(self._model_base())
        key = (movie, key, tuple(colors))
        if self.canvas and self.canvas[0] == key:
            return
        old = None
        if self.canvas and isinstance(self.canvas[0], tuple) and (
                self.canvas[0][0] is movie and self.canvas[0][2] == key[2]):
            if self.lcd.art:
                self.lcd.waiting = True  # finish the last change first
                return
            old = self.canvas[1]
        else:
            self._clear_stage()
            old = bytes(len(image))
        self.canvas = (key, image)
        self.lcd.art.extend(by_color(movie.changes(old, image, colors), 4000))

    def _draw_loading(self):
        """A cube that fills up while the file is read."""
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
        if self._now() - self.screen.created < LOADING_WAIT:
            return  # small files are ready before this page would be readable
        self._stage_hint(tr("Reading the file, %d%%") % percent)
        height = 44 * percent // 100
        old, new = self.drawn.get("cube"), loading_cube(height)
        if old == height:
            return
        self.drawn["cube"] = height
        before = (loading_cube(old) if old is not None else
                  [[None] * len(row) for row in new])
        colors = model_palette(self._model_base())
        rows = [[None if a == b or b is None else colors[b] for a, b in zip(p, q)]
                for p, q in zip(before, new)]
        x, y = self.STAGE_W // 2 - 36, 20
        self.lcd.art.extend(by_color(
            (color, (x + a, y + b, x + c, y + d))
            for color, (a, b, c, d) in find_rects(rows, 0)))

    def _again(self, delay):
        """Look at this screen again soon, unless it changes."""
        s, reactor = self.screen, self.printer.get_reactor()

        def step(eventtime):
            if self.screen is s:
                self.refresh()
        reactor.register_callback(step, reactor.monotonic() + delay)

    # ---- facts about the print ----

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

    def _printing_yet(self):
        """False while the printer heats, homes and levels."""
        elapsed = self._status("print_stats").get("print_duration", 0.)
        return elapsed > 0 or self.pd.status != "printing"

    def _layer(self, movie):
        return movie.find(self._status("virtual_sdcard").get("file_position", 0))

    def _layer_text(self, form="%d of %d"):
        movie = self._movie(self.pd.file_name)
        if not movie:
            return ""
        return tr(form) % (max(0, self._layer(movie) + 1), len(movie.layers))

    def _end_text(self, left):
        """Time of day, with the weekday if it is not today."""
        end = time.localtime(time.time() + left)
        today = datetime.date(*end[:3]) == datetime.date.today()
        return ("" if today else day_name(end, True) + " ") + time.strftime("%H:%M", end)

    def _seconds_left(self, elapsed):
        """From the slicer estimate and the file progress; None if unknown."""
        path, done = self.pd.file_name, self.progress
        self._check_file(path)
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

    def _job_name(self, path):
        name = os.path.splitext(os.path.basename(path or ""))[0]
        return without_time(name)

    # ---- print screens: the model, and a block below it ----

    def _switch(self, kind):
        """Another block below the same model."""
        s = self.screen
        page, s.page = s.page, 0
        s.kind, s.sel = kind, 1
        if page or not self.canvas:
            self.show(s)
        else:
            s.created = self._now()
            self.refresh()

    def _set_page(self, page):
        self.screen.page = page
        self.show(self.screen)

    # The texts beside or below the model

    def _info(self, big, title, lines, unit="%", word=None):
        """A number or a word in large letters, a title and up to two lines.

        Texts may be tuples: the first one that fits is taken."""
        x0, y0, w, _ = self.INFO
        wide = self.W > 240
        self._mode("info", "word" if word else "number")
        x = x0 + (6 if wide else 4)
        if word:
            font = "large" if text_width(word, "large") <= (w - 6 if wide else 110) else (
                "title")
            self._label(("info", "word"), x, y0 + (14 if wide else 4) + (
                0 if font == "large" else 7), w - 8 if wide else 122, word, font)
            self._label(("info", "sub"), x, y0 + (48 if wide else 42), w - 8 if wide else 110,
                        big, "text" if wide else "small", GREY)
            end = x + max(text_width(word, font), text_width(big, "small"))
        else:
            y, text = y0 + (11 if wide else 11), str(big)
            font = "huge" if len(text) < 4 else "large"
            width = text_width(text, font)
            old = self.drawn.get(("info", "number"))
            if old and (old[1], text_width(old[0], old[1])) != (font, width):
                # The unit moves, too
                spans = [self.drawn.pop(("info", key))[4] for key in ("number", "unit")]
                self._fill(BLACK, [(a, y - 2, b, y + FONTS["huge"][1] - 1)
                                   for a, b in spans if a <= b])
            self._label(("info", "number"), x - 2, y, width, text, font)
            self._label(("info", "unit"), x + 1 + width, y - 2, text_width(unit, "title"),
                        unit, "title", GREY)
            end = x + 1 + width + text_width(unit, "title")
        if wide:
            left, width, top, step, align = x, w - 6, y0 + 75, 20, "left"
        else:
            left = end + 6
            width, top, step, align = x0 + w - 6 - left, y0 + 5, 19, "right"
        self._label(("info", "title"), left, top, width,
                    first_fit(title, "title", width), "title", align=align)
        for n, (text, color) in enumerate(lines):
            self._label(("info", n), left, top + 27 + step * n, width,
                        first_fit(text, "small", width), "small", color, align=align)

    def _next_pause(self, path):
        """Text about the next planned pause, empty without one."""
        movie = self._movie(path)
        now = self._layer(movie) if movie else 0
        ahead = [n for n in self._pauses(path) if n > now]
        return tr("Pause at layer %d") % (min(ahead) + 1) if ahead else ""

    def _print_info(self, path):
        """What the running print is doing."""
        percent, elapsed = self._job()
        message = self._message_text()
        if not self._printing_yet():
            known = self.start and self.start.learned and self.start.left is not None
            step = tr(self._start_step() or "Preparing")
            self._info(self._start_percent(), step, [
                (self._minutes_left() if known else
                 "" if step == tr("Preparing") else tr("Preparing"), GREY),
                (message or "", WHITE)])
            return
        left = self._seconds_left(elapsed)
        time_left = "--" if left is None else long_time(left)
        title = time_left if left is None or self.W == 240 else (
            tr("%s left") % time_left, time_left)
        layer, pause = self._layer_text(), self._next_pause(path)
        line = layer and (tr("Layer %s") % layer,
                          tr("Layer %s") % self._layer_text("%d/%d"),
                          self._layer_text("%d/%d")), GREY
        paused = self.pd.status == "paused"
        if message:
            line = message, WHITE
        elif paused and self.paused_at is not None:
            line = tr("Before layer %d") % (self.paused_at + 1), GREY
        elif pause and not paused:
            line = pause, ORANGE
        self._info(tr("at %d%%") % percent if paused else percent, title, [
            ("" if left is None else tr("Ends %s") % self._end_text(left), GREY), line],
            word=tr("Paused") if paused else None)

    # The row at the lower edge: tiles, buttons or a hint

    def _tiles(self):
        """Nozzle, bed, speed and fan. Heaters show their goal until they reach it."""
        self._mode("row", "tiles")
        heat = self._heaters()
        x0, y0, _, _ = self.ROW
        speed = self._status("gcode_move").get("speed_factor", 1.)
        fan = self._status("fan").get("speed") or 0.
        for n, name in enumerate(("nozzle", "bed", "speed", "fan")):
            goal = 0
            if name in heat:
                value, goal = heat[name]
                text = "%d\u00b0" % value
                goal = goal if value < goal - 2 else 0
            else:
                text = "%d%%" % round(100 * (speed if name == "speed" else fan))
            if self.W > 240:
                self._tile_wide(name, x0 + 78 * n, y0, text, goal, goal and value / goal)
            else:
                self._tile_flat(name, x0 + 116 * (n % 2), y0 + 40 * (n // 2), text, goal)

    def _tile(self, name, x, y, w, h, icon, state):
        """The empty tile with its icon, only when it is new."""
        if self.drawn.get(("row", name)) != state:
            self.drawn = {key: value for key, value in self.drawn.items()
                          if not (isinstance(key, tuple) and key[:2] == ("row", name))}
            self.drawn["row", name] = state
            self._box(x, y, w, h, PANEL)
            self._image("stat_" + name, *icon)

    def _tile_wide(self, name, x, y, text, goal, part):
        if not goal:
            self._tile(name, x, y, 74, 72, (x + 27, y + 13), "still")
            self._label(("row", name, "value"), x + 2, y + 41, 70, text, "text", WHITE,
                        PANEL, "center")
            return
        self._tile(name, x, y, 74, 72, (x + 8, y + 9), "heating")
        self._label(("row", name, "value"), x + 29, y + 8, 38, text, "text", WHITE, PANEL,
                    "right")
        self._label(("row", name, "goal"), x + 4, y + 32, 66, tr("to %d\u00b0") % goal,
                    "small", ORANGE, PANEL, "center")
        self._bar(("row", name, "bar"), x + 8, y + 56, 58, part, TRACK)

    def _tile_flat(self, name, x, y, text, goal):
        self._tile(name, x, y, 112, 36, (x + (8 if goal else 22), y + 8), bool(goal))
        self._label(("row", name, "value"), x + (32 if goal else 48), y + 7, 40, text,
                    "text", WHITE, PANEL)
        if goal:
            self._label(("row", name, "goal"), x + 72, y + 9, 33, "%d\u00b0" % goal,
                        "small", ORANGE, PANEL, "right")

    def _large_buttons(self, labels, sel, off=()):
        """Buttons as large as the tiles that they replace."""
        self._mode("row", ("buttons", len(labels)))
        x, y, w, h = self.ROW
        count, gap = len(labels), 4
        size, rest = divmod(w - gap * (count - 1), count)
        font = "text" if all(text_width(label, "text") <= size - 6
                             for label in labels) else "small"
        for n, label in enumerate(labels):
            width, on = size + (rest if n == count // 2 else 0), n == sel
            back = ORANGE if on else PANEL
            color = BLACK if on else GREY if n in off else WHITE

            def draw(x=x, width=width, back=back, color=color, label=label):
                self._box(x, y, width, h, back)
                text = fit(label, font, width - 4)
                self._print_text(x + (width - text_width(text, font)) // 2,
                                 y + (h - FONTS[font][1]) // 2, text, font, color, back)
            self._put(("row", n), (label, on, n in off, font), draw)
            x += width + gap

    def _hint(self, text, part=None):
        """One wide tile: what the knob does, and how far it was turned."""
        self._mode("row", "hint")
        x, y, w, h = self.ROW
        self._put(("row", "card"), 1, lambda: self._box(x, y, w, h, PANEL))
        self._label(("row", "hint"), x + 8, y + (h // 2 - 11 if part is None else 14),
                    w - 16, text, "text", WHITE, PANEL, "center")
        if part is not None:
            self._bar(("row", "bar"), x + 14, y + 48, w - 28, part, TRACK)

    def _popup(self, key, area, text):
        """A card with a message, up to three lines."""
        x, y, w, h = area

        def draw():
            self._box(x, y, w, h, PANEL)
            self._fill(ORANGE, [(x + 10, y + 12, x + 13, y + h - 13)])
            width = w - 34
            font, most = "text", (h - 12) // 22
            lines = wrap(text, font, width)
            if len(lines) > most:
                font, most = "small", (h - 10) // 18
                lines = wrap(text, font, width)
            if len(lines) > most:
                lines = lines[:most - 1] + [fit(" ".join(lines[most - 1:]), font, width)]
            step = FONTS[font][1]
            top = y + (h - step * len(lines)) // 2
            for n, line in enumerate(lines):
                self._print_text(x + 24, top + step * n, line, font, WHITE, PANEL)
        self._put(key, text, draw)

    def _popup_row(self):
        """A message in the place of the tiles, True if there is one."""
        text = self.popups.show(self._now())
        if text:
            self._mode("row", "popup")
            self._popup(("row", "popup"), self.ROW, text)
        return bool(text)

    def _draw_view(self, s):
        if s.page:
            (self._draw_heat if s.page == 1 else self._draw_details)(s)
            return
        s.path = self.pd.file_name
        self._draw_stage(s.path, True)
        self._print_info(s.path)
        if not self._popup_row():
            self._tiles()

    def _draw_print(self, s):
        """Buttons in the place of the tiles, everything else stays."""
        s.path = self.pd.file_name
        self._draw_stage(s.path, True)
        self._print_info(s.path)
        self._large_buttons((tr("Tune"), tr("Resume") if self.pd.status == "paused" else
                             tr("Pause"), tr("Stop")), s.sel)

    def _start_percent(self):
        if self.start is None:
            self._begin_start()
            self._watch_start()
        return self.start.percent if self.start is not None else 0

    def _start_step(self):
        """What the printer is doing right now, in one word."""
        start, heat = self.start, self._heaters()
        for step, name in (("homing", "Homing"), ("mesh", "Leveling"),
                           ("load", "Loading mesh"), ("nozzle", "Heating"),
                           ("bed", "Heating")):
            if step in heat and heat[step][0] >= heat[step][1] - 2:
                continue  # it only holds a temperature, or is off
            if start and step in start.active and step not in start.done:
                return name
        return ""

    def _minutes_left(self):
        minutes = int(self.start.left / 60. + .5)
        return tr("About %d min") % minutes if minutes else tr("Less than 1 min")

    def _draw_heat(self, s):
        """The temperatures of the last minutes, and how steady they are."""
        x, y, w, h = self.HEAT
        self._put("heat", 1, lambda: self._box(x, y, w, h, PANEL))
        self._draw_plot(self.HEAT_X, y + 12, 0, h - 40, self.HEAT_COLUMNS, PANEL)
        minutes = self.HEAT_COLUMNS * 4 * self._update_interval / 60.
        foot = y + h - 25
        self._label("from", self.HEAT_X, foot, 90, "-%d min" % round(minutes), "small",
                    GREY, PANEL)
        self._label("now", self.HEAT_X + 2 * self.HEAT_COLUMNS - 90, foot, 90, tr("now"),
                    "small", GREY, PANEL, "right")
        if self._popup_row():
            return
        self._mode("row", "heat")
        heat, swing = self._heaters(), self._swing()
        x0, y0, w0, h0 = self.ROW
        size = (w0 - 4) // 2
        for n, name in enumerate(("nozzle", "bed")):
            x, wide = x0 + n * (size + 4), self.W > 240
            value, goal = heat[name]
            self._tile(name, x, y0, size, h0, (x + 10, y0 + (26 if wide else 14)), "page")
            self._label(("row", name, "value"), x + 36, y0 + (23 if wide else 11), 48,
                        "%d\u00b0" % value, "title", WHITE, PANEL)
            steady = swing.get(name)
            note = "" if not goal else ("+/-%.1f\u00b0" % steady if steady is not None
                                        else tr("to %d\u00b0") % goal)
            color = ORANGE if goal and (abs(value - goal) > 2 if steady is None
                                       else steady > 2.) else GREY
            if wide:
                self._label(("row", name, "note"), x + 84, y0 + 27, size - 92, note,
                            "small", color, PANEL, "right")
            else:
                self._label(("row", name, "note"), x + 4, y0 + 45, size - 8, note,
                            "small", color, PANEL, "center")

    def _swing(self):
        """Largest distance from the goal lately, only while a heater holds it."""
        result = {}
        for n, name in enumerate(("nozzle", "bed")):
            goals = {pair[n][1] for pair in self.exact}
            away = [abs(pair[n][0] - pair[n][1]) for pair in self.exact]
            if len(away) >= 15 and len(goals) == 1 and min(goals) > 0 and max(away) < 10.:
                result[name] = max(away)
        return result

    def _draw_details(self, s):
        """More numbers of a running print."""
        self._draw_top(s.title)
        elapsed = self._status("print_stats").get("print_duration", 0.)
        move, motion = self._status("gcode_move"), self._status("motion_report")
        flow = max(0., motion.get("live_extruder_velocity") or 0.) * 2.405
        position = move.get("gcode_position") or (0, 0, 0)
        used = (self._status("print_stats").get("filament_used") or 0.) / 1000.
        self._facts([
            (tr("Speed"), "%d mm/s" % (motion.get("live_velocity") or 0.)),
            (tr("Flow"), "%.1f mm3/s" % flow),
            (tr("Height"), "%.1f mm" % position[2]),
            (tr("Layer"), self._layer_text("%d/%d") or "--"),
            (tr("Time"), long_time(elapsed)),
            (tr("Used"), "%.1f m" % used),
            (tr("Spool"), self._spool_left() or "--")], 14, 46, self.W - 28,
            27 if self.W > 240 else 32)

    def _draw_begin(self, s):
        self._draw_stage(s.path, False, -1)
        self._info(0, tr("Starting"), [(self._job_name(s.path), GREY)])
        self._tiles()

    def _draw_done(self, s):
        self._draw_stage(s.path, False)
        self._mode("info", "done")
        stats, movie = self._status("print_stats"), self._movie(s.path)
        used = (stats.get("filament_used") or 0.) / 1000.
        took = long_time(stats.get("print_duration", 0.))
        used = "%.1f m" % used if used >= .1 else ""
        layers = tr("%d layers") % len(movie.layers) if movie else ""
        both = ", ".join(t for t in (used, layers) if t)
        x0, y0, w, _ = self.INFO
        wide = self.W > 240
        x, y = x0 + (6 if wide else 4), y0 + (10 if wide else 14)

        def check():
            self._box(x, y, 44, 44, ORANGE)
            self._fill(BLACK, [(x + 9 + n, y + 19 + n, x + 10 + n, y + 25 + n)
                               for n in range(0, 9, 2)]
                       + [(x + 19 + n, y + 27 - n, x + 20 + n, y + 33 - n)
                          for n in range(0, 16, 2)])
        self._put(("info", "check"), 1, check)
        done = tr("Done")
        font = "large" if text_width(done, "large") <= 92 else "title"
        self._label(("info", "word"), x + 52, y + (4 if font == "large" else 9), 94, done,
                    font)
        if wide:
            self._label(("info", "title"), x, y0 + 64, w - 8, took, "title")
            self._label(("info", 0), x, y0 + 94, w - 8, first_fit((both, used), "small",
                                                                  w - 8), "small", GREY)
            self._label(("info", 1), x, y0 + 114, w - 8, self._job_name(s.path), "small",
                        GREY)
        else:
            left = x + 52 + text_width(done, font) + 4
            size = x0 + w - 6 - left
            for n, (text, color) in enumerate(((took, WHITE), (used, GREY),
                                               (layers, GREY))):
                self._label(("info", n), left, y0 + 8 + 19 * n, size,
                            first_fit((text, ""), "small", size), "small", color,
                            align="right")
        self._large_buttons((tr("Print again"), tr("Close")), s.sel)

    def _draw_start(self, s):
        movie = self.movie[1] if self.movie[0] == s.path else None
        self._draw_stage(s.path, False, s.scrub)
        if s.scrub is not None:
            self._pick_block(s, tr("Click: options"))
            return
        info, left = s.info, self.spool["left"] if self.spool else None
        grams = info.get("grams", 0)
        pauses = len(self._pauses(s.path))
        amount = " ".join(t for t in ("%d g" % round(grams) if grams >= .5 else "",
                                      info.get("type", "")) if t)
        note, color = "", ORANGE
        if self._wrong_filament(info):
            note = tr("Spool is %s, not %s") % (self.spool["material"], info["type"])
        elif left is not None and grams > left:
            note = tr("Only %d g left, needs %d g") % (left, round(grams))
        elif pauses:
            note, color = (tr("1 pause planned") if pauses == 1
                           else tr("%d pauses planned") % pauses), GREY
        self._mode("info", "start")
        x0, y0, w, _ = self.INFO
        name = self._job_name(s.path)
        took = long_time(info["seconds"]) if info.get("seconds") else ""
        if self.W > 240:
            x, width = x0 + 6, w - 8
            names = wrap(name, "text", width)
            if len(names) > 2:
                names = [names[0], fit(" ".join(names[1:]), "text", width)]
            notes = wrap(note, "small", width)[:2]
            for n in range(2):
                self._label(("info", "name", n), x, y0 + 5 + 21 * n, width,
                            names[n] if n < len(names) else "", "text")
                self._label(("info", "note", n), x, y0 + 113 + 18 * n, width,
                            notes[n] if n < len(notes) else "", "small", color)
            top = y0 + (56 if len(names) > 1 else 45)
            if self.drawn.get(("info", "top"), top) != top:
                for key in ("title", 0):
                    self.drawn.pop(("info", key), None)
                self._fill(BLACK, [(x, y0 + 47, x + width - 1, y0 + 104)])
            self.drawn["info", "top"] = top
            self._label(("info", "title"), x, top, width, took, "title")
            self._label(("info", 0), x, top + 28, width, amount, "small", GREY)
        else:
            x, width = x0 + 4, w - 8
            size = text_width(amount, "small")
            self._label(("info", "name", 0), x, y0 + 4, width, name, "text")
            self._label(("info", "title"), x, y0 + 26, width - size - 6, took, "title")
            self._label(("info", 0), x + width - 110, y0 + 31, 110, amount, "small", GREY,
                        align="right")
            self._label(("info", "note", 0), x, y0 + 52, width, note, "small", color)
        self._large_buttons((tr("Print"), tr("Layers"), tr("Back")), s.sel,
                            () if movie else (1,))

    def _pick_block(self, s, hint):
        """A chosen layer in place of the percentage."""
        total = len(self.movie[1].layers)
        planned = s.scrub in self._pauses(s.path)
        self._info(s.scrub + 1, (tr("of %d layers") % total, tr("of %d") % total), [
            (tr("Pause planned") if planned else "", ORANGE)], unit="")
        self._hint(hint, (s.scrub + 1.) / total)

    def _draw_pick(self, s):
        self._draw_stage(s.path, False, s.scrub)
        back = s.scrub == s.first
        self._pick_block(s, tr("Click: go back") if back else tr("Click: pause here"))

    def _draw_skip(self, s):
        """Whole model with the chosen part highlighted."""
        movie = self.movie[1]
        gone = self._status("exclude_object").get("excluded_objects", [])
        name = s.parts[s.sel] if s.sel < len(s.parts) else None
        shift = [0] * 256
        for n, part in enumerate(movie.names):
            shift[n + 1] = 6 if part in gone else 3 if part == name else 0
        full = movie.image(-1)
        self._paint_model(movie, (name, len(gone)), bytes(
            v + shift[o] if v >= MODEL else v for v, o in zip(full, movie.owners)))
        self._mode("info", "skip")
        x0, y0, w, _ = self.INFO
        self._label(("info", "name", 0), x0 + 6, y0 + 10, w - 8,
                    tr("Back") if name is None else part_name(name), "title")
        self._label(("info", 0), x0 + 6, y0 + 38, w - 8, "" if name is None else (
            tr("%d of %d") % (s.sel + 1, len(s.parts))), "small", GREY)
        self._hint(tr("Click: go back") if name is None else
                   tr("Already skipped") if name in gone else tr("Click: skip this part"))

    # ---- other pages ----

    def _draw_plot(self, x0, y0, width, height, columns=112, back=BLACK):
        """Nozzle in color and bed in grey over the last minutes."""
        data = list(self.history)[-columns:]
        heat = self._heaters()
        peak = max([60, heat["nozzle"][1], heat["bed"][1]] + [max(p) for p in data])
        scale = (int(peak) // 50 + 1) * 50
        left = x0 + (max(0, width - 2 * columns)) // 2
        last = y0 + height - 1

        def y_of(value):
            return last - int((height - 3) * max(0., min(1., value / float(scale))))
        marks = [] if back == BLACK else [v for v in (100, 200) if v < scale]
        if self._put("graph", scale, lambda: self.lcd.draw_rectangle(
                1, back, left, y0, left + 2 * columns - 1, last)):
            for column in range(columns):
                self.drawn.pop(("column", column), None)
            for n, value in enumerate((100, 200) if back != BLACK else ()):
                self.drawn.pop(("mark", n), None)
                self.lcd.draw_rectangle(1, back, x0 - 34, y0, x0 - 1, last)
            if back != BLACK:
                self.lcd.art.append((TRACK, (left, last, left + 2 * columns - 1, last)))
            for n, value in enumerate(marks):
                self._label(("mark", n), x0 - 34, y_of(value) - 9, 30, "%d\u00b0" % value,
                            "small", GREY, back)
                self.lcd.art.append((TRACK, (left, y_of(value), left + 2 * columns - 1,
                                             y_of(value))))
        layers = [], [], [], []
        for n in range(len(data)):
            column = columns - len(data) + n
            now, before = data[n], data[max(0, n - 1)]
            spans = tuple((min(y_of(a), y_of(b)) - 1, max(y_of(a), y_of(b)))
                          for a, b in zip(now, before))
            key = ("column", column)
            if self.drawn.get(key) == spans:
                continue
            x = left + 2 * column
            if key in self.drawn:
                layers[0].append((back, (x, y0, x + 1, last)))
            self.drawn[key] = spans
            layers[1].extend((PANEL if back == BLACK else TRACK, (x, y, x + 1, y))
                             for y in [last] + [y_of(v) for v in marks])
            layers[2].append((GREY, (x, spans[1][0], x + 1, spans[1][1])))
            layers[3].append((ORANGE, (x, spans[0][0], x + 1, spans[0][1])))
        if not self.lcd.art or len(self.lcd.art) <= len(marks) + 1:
            for layer in layers:
                self.lcd.art.extend(layer)
        else:
            for n in range(columns):
                self.drawn.pop(("column", n), None)

    def _draw_graph(self, s):
        self._draw_top("graph")
        x, y, width, height = self.PLOT
        height = self.H - y - 72
        self._draw_plot(x, y, width, height)
        heat = self._heaters()
        self._facts([(name, tr("%d\u00b0 of %d\u00b0") % heat[step] if heat[step][1]
                      else "%d\u00b0" % heat[step][0])
            for step, name in (("nozzle", tr("Nozzle")), ("bed", tr("Bed")))],
            14, y + height + 12, self.W - 28, 25)

    def _draw_mesh(self, s):
        self._draw_top("mesh")
        matrix = self._status("bed_mesh").get("probed_matrix") or [[]]
        x, y, fact_x, fact_y = self.MESH
        if not matrix[0]:
            self._label("none", 14, 60, self.W - 28, tr("Not measured yet"), "text", GREY)
        else:
            low = min(min(row) for row in matrix)
            high = max(max(row) for row in matrix)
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
                    self.lcd.draw_rectangle(1, BLACK, x, y, x + 207, y + 143)
                    self.lcd.art.extend(by_color(
                        (color, (x + a, y + b, x + c, y + d))
                        for color, (a, b, c, d) in find_rects(rows, 0)))
                    self.refresh()
                self._background(lambda: render_mesh(copy, 208, 144), done)
            self._facts([(tr("Range"), "%.2f" % (high - low)), (tr("High"), "%+.2f" % high),
                         (tr("Low"), "%+.2f" % low)], fact_x, fact_y,
                        self.W - 14 - fact_x, 24)
        self._buttons((tr("Measure"), tr("Back")), s.sel)

    def _draw_probe(self, s):
        z = self.manual_probe.status.get("z_position")
        step = self.MANUAL_PROBE_STEPS[self.manual_probe_step_index]
        x, width = 16, self.W - 32
        self._label("z", x, self.ASK_Y, width,
                    "Z  %.3f" % z if z is not None else "Z  --", "large")
        self._label("step", x, self.ASK_Y + 44, width, tr("Step %.2f mm") % step, "text",
                    ORANGE)
        for n, hint in enumerate((tr("Turn: move the nozzle"), tr("Click: change the step"),
                                  tr("Hold: save the position"))):
            self._label(("hint", n), x, self.ASK_Y + 80 + 23 * n, width, hint, "text",
                        GREY)

    def _draw_saver(self, s):
        clock = time.strftime("%H:%M")
        x = self.W // 2 - sum(BIG_DIGITS[c][0] for c in clock) // 2
        old, y = self.drawn.get("saver", " " * 5), self.SAVER_Y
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
        self._label("date", 12, y + 76, self.W - 24, long_date(time.localtime()),
                    "text", GREY, align="center")

    def _draw_timeleft(self, s):
        """While nobody touches the knob: readable from the other side of the room."""
        percent, elapsed = self._job()
        left, y = self._seconds_left(elapsed), self.SAVER_Y
        if left is None:
            parts, note = [(str(percent), "%")], tr("printed")
        else:
            minutes = max(1, int(left) // 60)
            hours, rest = divmod(minutes, 60)
            if not hours:
                parts = [(str(minutes), "min")]
            elif hours > 9 and self.W == 240:
                parts = [(str(hours), "h")]
            else:
                parts = [(str(hours), "h"), ("%02d" % rest, "m")]
            note = tr("left, ends %s") % self._end_text(left)
        self._big_parts(parts, y)
        self._label("note", 12, y + 74, self.W - 24, note, "text", GREY,
                    align="center")
        self._bar("bar", 24, y + 110, self.W - 48, percent / 100.)
        layer = self._layer_text()
        if left is not None:
            self._label("percent", 24, y + 128, 60, "%d%%" % percent, "small", GREY)
        self._label("layer", 68, y + 128, self.W - 92,
                    layer and tr("Layer %s") % layer, "small", GREY, align="right")

    def _big_parts(self, parts, y):
        """Large digits, each group with a unit; only what changed is drawn."""
        shape = [(len(digits), unit) for digits, unit in parts]
        old = self.drawn.get("digits")
        if not old or old[0] != shape:
            if old:
                self._fill(BLACK, [(0, y, self.W - 1, y + 65)])
            old = None
        width = sum(sum(BIG_DIGITS[c][0] for c in digits) + 4 + text_width(unit, "large")
                    for digits, unit in parts) + 12 * (len(parts) - 1)
        x, before = (self.W - width) // 2, old[1] if old else ""
        everything = "".join(digits for digits, _ in parts)
        n = 0
        for digits, unit in parts:
            for char in digits:
                w, rects = BIG_DIGITS[char]
                if not before or before[n] != char:
                    if before:
                        self._fill(BLACK, [(x, y, x + w - 1, y + 63)])
                    data = bytes.fromhex(rects)
                    self.lcd.art.extend((WHITE, (
                        x + data[k], y + data[k + 1], x + data[k + 2],
                        y + data[k + 3])) for k in range(0, len(data), 4))
                x, n = x + w, n + 1
            if not before:
                self._print_text(x + 4, y + 30, unit, "large", GREY)
            x += 16 + text_width(unit, "large")
        self.drawn["digits"] = (shape, everything)

    # ---- before the first line ----

    def handle_ready(self):
        # Klipper sends no event when Z is homed with a probe, so follow G28
        if self.home_command is None:
            self.home_command = self.gcode.register_command("G28", None)
            if self.home_command is not None:
                self.gcode.register_command("G28", self._cmd_home)
        # Without an old mesh, for example after a restart, nothing else shows
        # that the leveling has begun
        if self.level_command is None:
            self.level_command = self.gcode.register_command("BED_MESH_CALIBRATE", None)
            if self.level_command is not None:
                self.gcode.register_command("BED_MESH_CALIBRATE", self._cmd_level)
        # M300 may be a macro already
        if self.beeper:
            own = self.gcode.register_command("M300", None)
            self.gcode.register_command("M300", own or self.cmd_M300)
        super().handle_ready()
        if self.message_commands is None:
            self.message_commands = []
            for name in ("M117", "M118"):
                self._follow_messages(name)

    def _follow_messages(self, name):
        """Keep the command as it is and show its text for a moment, too."""
        command = self.gcode.register_command(name, None)
        if command is None:
            return  # M118 needs [respond]

        def follow(gcmd):
            command(gcmd)
            try:
                if self.settings["popups"]:
                    self.popups.add(self._now(), gcmd.get_raw_command_parameters())
                    if self.popups.text is None:
                        self.refresh()
            except Exception:
                logging.exception("e3v3se_ui: could not show a message")
        self.message_commands.append(name)
        self.gcode.register_command(name, follow, when_not_ready=name == "M118")

    def _cmd_home(self, gcmd):
        self._note_homing(False)
        self.home_command(gcmd)
        self._note_homing(True)

    def _cmd_level(self, gcmd):
        self._note_leveling(False)
        self.level_command(gcmd)
        self._note_leveling(True)

    def _note_leveling(self, finished):
        try:
            if self.start is not None and not (finished and self._mesh()[0] is None):
                self.start.leveling(self._now(), finished)
                self.refresh()
        except Exception:
            logging.exception("e3v3se_ui: could not follow the leveling")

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

    # ---- screens ----

    def _base_screen(self):
        if self.pd.status == "paused":
            return self._controls_screen()
        if self._job_active():
            screen = Screen("view", "printing", "print")
            screen.path = self.pd.file_name
        else:
            screen = Screen("home", "main", "home")
        return screen

    def _controls_screen(self):
        screen = Screen("print", "printing", "print")
        screen.path, screen.sel = self.pd.file_name, 1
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
                     1, 10, 0, limit, "%d\u00b0")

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
            rows.append(Row("preheat", text=material_name(name), note="%d\u00b0, %d\u00b0" % tuple(temps),
                            action=lambda t=temps: self._preheat(t)))
        rows.append(Row("cool", "cool", action=self._cooldown))
        self.show(Screen("menu", "preheat", "preheat", rows))

    def _menu_control(self, sel=0):
        screen = Screen("menu", "control", "move", [
            self._back(3),
            Row("move", "axis", more=True, action=self._menu_move),
            Row("nozzle", "heat", more=True, action=self._menu_heat),
            Row("home", "home", action=self._home_axes),
            Row("motor", "motor", action=lambda: self._run("M84")),
            Row("mesh", "calib", more=True, action=self._menu_calibration)])
        screen.sel = sel
        self.show(screen)

    # ---- calibration ----

    def _menu_calibration(self, sel=0):
        known = self.gcode.ready_gcode_handlers
        rows = [Row("back", "back", action=lambda: self._menu_control(5)),
                Row("mesh", "level", action=self._measure_bed)]
        if "PROBE_CALIBRATE" in known:
            rows.append(Row("z", "zoff", more=True, action=self._ask_probe))
        rows.append(Row("fan", "fantest", action=self._test_fan))
        if "PID_CALIBRATE" in known:
            rows += [Row("nozzle", text=tr("Tune nozzle heater"), more=True,
                         action=lambda: self._ask_pid("extruder", 200)),
                     Row("bed", text=tr("Tune bed heater"), more=True,
                         action=lambda: self._ask_pid("heater_bed", 60))]
        screen = Screen("menu", "calib", "mesh", rows)
        screen.sel = sel
        self.show(screen)

    def _ask_start(self, title, line, start):
        if self._job_active():
            self.show_popup(tr("Not possible during a print."))
            return
        self.show(Screen("menu", title, "info", [
            Row("back", "back", action=self._menu_calibration),
            Row("ok", "start", action=start)], [line]))

    def _ask_probe(self):
        def start():
            self.probing = True
            self.show(Screen("menu", "wait", "z", lines=[
                tr("Z offset"), tr("The printer homes and touches the bed.")]))
            self._run("G28\nPROBE_CALIBRATE")
        self._ask_start("probe", tr("Lay a sheet of paper on the bed. You lower the "
                        "nozzle until the paper only just moves."), start)

    def _ask_pid(self, heater, target):
        name = "nozzle" if heater == "extruder" else "bed"

        def start():
            screen = Screen("menu", "pid", name)
            screen.swing = Swing(target, 2 if name == "nozzle" else 6)

            def tick():
                heat = self._heaters()[name][0]
                # Klipper takes the values from the last of 12 turning points, the
                # first one is the start
                peaks = list(getattr(self._heater_control(heater), "peaks", ()))
                count = min(12, len(peaks))
                screen.swing.add(heat, peaks)
                screen.sub = tr(LABELS[name]) + ", " + (
                    tr("round %d of %d") % (max(1, count // 2), 6) if count > 1
                    else tr("to %d\u00b0") % target)
                screen.part = max(screen.part, .2 * min(1., heat / float(target))
                                  if count < 2 else .2 + .8 * (count - 1) / 11.)

            def done():
                if self.screen is not screen:
                    return
                if self._status("configfile").get("save_config_pending"):
                    self._ask_save([tr("Klipper restarts to save the new heater values.")],
                                   "SAVE_CONFIG", self._menu_calibration)
                else:
                    self._menu_calibration()
            screen.part, screen.tick = 0., tick
            tick()
            self.show(screen)
            self._run("PID_CALIBRATE HEATER=%s TARGET=%d\nTURN_OFF_HEATERS" % (
                heater, target), done)
        self._ask_start("pid", (
            tr("The nozzle heats to %d\u00b0 several times. This takes about 5 minutes.") if name == "nozzle" else
            tr("The bed heats to %d\u00b0 several times. This takes 10 or more minutes.")) % target, start)

    def _heater_control(self, name):
        try:
            return self.printer.lookup_object("heaters").lookup_heater(name).control
        except Exception:
            return None

    def _test_fan(self):
        if self._job_active():
            self.show_popup(tr("Not possible during a print."))
            return
        before = self._status("fan").get("speed") or 0.
        begun = self._now()
        screen = Screen("menu", "fantest", "fan", lines=[
            tr("The fan at the nozzle runs at full speed.")])

        def leave():
            self._run("M106 S%d" % round(before * 255))
            self._menu_calibration()

        def failed():
            leave()
            self.show_popup(tr("Check the cable of the fan and if something "
                            "blocks its blades."), badge="warn")

        def tick():
            screen.part = min(1., (self._now() - begun) / 4.)
            if screen.part < 1.:
                return
            speed = self._status("fan").get("rpm")
            screen.lines = [tr("Does it blow?") + (
                " " + tr("It reports %d turns per minute.") % speed if speed else "")]
            screen.rows = [Row("ok", text=tr("Yes"), action=leave),
                           Row("back", text=tr("No"), action=failed)]
            screen.tick = None
        screen.part, screen.tick = 0., tick
        self.show(screen)
        self._run("M106 S255")

    # ---- settings of the screen ----

    def _read_settings(self):
        try:
            with open(os.path.expanduser(SETTINGS)) as f:
                stored = json.load(f)
            for key, name, choices in CHOICES:
                if stored.get(key) in [value for value, _ in choices]:
                    self.settings[key] = stored[key]
                    self.changed[key] = stored[key]
        except (OSError, ValueError, AttributeError):
            pass

    def _next_setting(self, key, choices):
        values = [value for value, _ in choices]
        now = self.settings[key]
        self.settings[key] = self.changed[key] = values[
            (values.index(now) + 1) % len(values) if now in values else 0]
        try:
            path = os.path.expanduser(SETTINGS)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path + ".new", "w") as f:
                json.dump(self.changed, f)
            os.rename(path + ".new", path)
        except OSError:
            logging.exception("e3v3se_ui: could not save the settings")

    def _setting_name(self, key, choices):
        now = self.settings[key]
        return tr(dict(choices).get(now, "%d s" % now if key == "dim" else ""))

    def _next_language(self, choices):
        self._next_setting("language", choices)
        set_language(self.settings["language"])
        self._menu_screen(self.screen.sel)

    def _menu_screen(self, sel=0):
        rows = [Row("back", "back", action=self._menu_settings)]
        for key, name, choices in CHOICES:
            if key == "sounds" and self.beeper is None:
                continue
            rows.append(Row("info", text=tr(name),
                            note=lambda k=key, c=choices: self._setting_name(k, c),
                            action=lambda k=key, c=choices: self._next_setting(k, c)
                            if k != "language" else self._next_language(c)))
        screen = Screen("menu", "screen", "settings", rows)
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
        self.show(Screen("menu", "wait", "home", lines=[tr("Homing"), tr("All axes move to their end.")]))
        self._run("G28", done)

    def _axis_value(self, axis):
        index = "xyz".index(axis)
        toolhead = self._status("toolhead")

        def apply(v):
            if not self._homed():
                self.show_popup(tr("Home the printer first (Auto home)."), badge="warn")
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
            self.show_popup(tr("Nozzle is too cold. Preheat it first."), badge="warn")
            return
        self._run("SAVE_GCODE_STATE NAME=_e3v3se_ui\nM83\nG1 E%d F300\n"
                  "RESTORE_GCODE_STATE NAME=_e3v3se_ui" % v)

    def _menu_move(self):
        rows = [Row("back", "back", action=lambda: self._menu_control(1)),
                Row("home", "home", action=self._home_axes)]
        for axis, icon in (("x", "x"), ("y", "y"), ("z", "zaxis")):
            rows.append(Row(icon, "m" + axis, value=self._axis_value(axis)))
        rows += [Row("e", "me", value=Value(lambda: 0, self._extrude, 1, 5,
                                            -50, 50, "%d mm")),
                 Row("motor", "motor", action=lambda: self._run("M84"))]
        self.show(Screen("menu", "move", "move", rows))

    def _menu_macros(self):
        rows = [self._back(5)]
        for macro in self.custom_macros:
            rows.append(Row("macro", text=macro["label"],
                            action=lambda m=macro: self._run(m["gcode"])))
        self.show(Screen("menu", "macros", "macro", rows))
        if not self.custom_macros:
            self.screen.lines = [tr("No macros yet. Add sections named "
                                 "[e3v3se_display MACRO1] to printer.cfg.")]

    def _menu_settings(self, sel=0):
        screen = Screen("menu", "settings", "settings", [
            self._back(4),
            Row("z", "zoff", value=self._z_value()),
            Row("save", "savez", action=self._save_z),
            Row("spool", "spool", more=True,
                action=lambda: self._menu_spools(self._menu_settings)),
            Row("settings", "screen", more=True, action=self._menu_screen),
            Row("stop", "restart", more=True, action=self._ask_restart),
            Row("info", "info", more=True, action=self._menu_info)])
        screen.sel = sel
        self.show(screen)

    def _menu_info(self):
        self.show(Screen("menu", "info", "info", [
            Row("back", "back", action=lambda: self._menu_settings(6)),
            Row("graph", "graph", more=True, action=self._show_graph),
            Row("mesh", "mesh", more=True, action=self._show_mesh),
            Row("stats", "stats", more=True, action=self._show_stats),
            Row("nozzle", "sensors", more=True, action=self._show_sensors),
            Row("info", "system", more=True, action=self._show_system),
            Row("info", "phone", more=True, action=self._show_phone)]))

    def _show_phone(self):
        """QR codes: Mainsail of this printer, and the help for this screen."""
        address, _ = network_info()
        codes = [(tr("Help"), HELP, tr("Guide, and what errors of Klipper mean"))]
        if re.match(r"[\d.]+$", address):
            codes.insert(0, (tr("This printer"), "http://" + address, address + "\n" + tr(
                "Your phone has to be in the same Wi-Fi")))
        screen = Screen("qr", "phone", "info", [
            Row("back", action=self._menu_info) for _ in codes])
        screen.codes = codes
        self.show(screen)

    def _show_sensors(self):
        """Live values, also those of [temperature_sensor] sections."""
        def tick():
            facts = []
            for step, name, source in (("nozzle", tr("Nozzle"), "extruder"),
                                       ("bed", tr("Bed"), "heater_bed")):
                power = self._status(source).get("power") or 0.
                facts.append((name, tr("%d\u00b0, %d%% power") % (
                    self._heaters()[step][0], round(100 * power))))
            for name, sensor in self.printer.lookup_objects("temperature_sensor"):
                value = sensor.get_status(self._now()).get("temperature")
                if value is not None:
                    facts.append((name.split(None, 1)[-1].replace("_", " ")
                                  .capitalize().replace(" pi", " Pi")[:16], "%d\u00b0" % value))
            load = self._status("system_stats").get("sysload")
            if load is not None:
                facts.append((tr("Pi load"), "%.2f" % load))
            screen.facts = facts
        screen = self._info_page("sensors", [])
        screen.tick = tick
        tick()

    def _ask_restart(self):
        if self._job_active():
            self.show_popup(tr("Not possible during a print."))
            return

        def restart():
            self.show(Screen("menu", "wait", "info", lines=[tr("Restarting"), tr("Klipper is back in a moment.")]))
            self._run("FIRMWARE_RESTART")
        screen = Screen("menu", "restart", "stop", [
            Row("back", "back", action=self._menu_settings),
            Row("stop", text=tr("Restart"), action=restart)],
            [tr("Changes that are not saved, like the Z offset, are lost.")])
        offset = self._status("gcode_move")["homing_origin"][2]
        if abs(offset) >= .0005:
            screen.tiles = lambda: [(tr("Z offset, not saved"), "%+.3f" % offset)]
        self.show(screen)

    def _info_page(self, title, facts, lines=()):
        """Names and values, or a line of text while there are none."""
        screen = Screen("menu", title, "info", [
            Row("back", "back", action=self._menu_info)], lines)
        screen.facts = None if lines else facts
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
            tr("Leveling the bed"), tr("This takes a few minutes.")])
        self.show(waiting)

        def done():
            if self.screen is waiting:
                if self._status("configfile").get("save_config_pending"):
                    self._ask_save([tr("Klipper restarts to save the new bed mesh.")],
                                   "SAVE_CONFIG", self._show_mesh)
                else:
                    self._show_mesh()
        home = "" if self._homed() else "G28\n"
        self._run(home + "BED_MESH_CALIBRATE", done)

    def _show_stats(self):
        screen = self._info_page("stats", [], [tr("Asking Moonraker")])

        def done(totals):
            if self.screen is not screen:
                return
            if not totals:
                self._info_page("stats", [], [tr("No statistics available.")])
                return
            self._info_page("stats", [
                (tr("Prints"), "%d" % totals.get("total_jobs", 0)),
                (tr("Print time"), "%.1f h" % (totals.get("total_print_time", 0) / 3600.)),
                (tr("Longest print"), "%.1f h" % (totals.get("longest_print", 0) / 3600.)),
                (tr("Filament"), "%.1f m" % (
                    totals.get("total_filament_used", 0) / 1000.))])
        self._background(lambda: self._fetch(
            "/server/history/totals")["job_totals"], done)

    def _show_system(self):
        self.pd.get_additional_values()
        version = str(self.printer.get_start_args().get("software_version", "?"))
        address, wifi = network_info()
        self._info_page("system", [
            ("Tile UI", " ".join((VERSION, BUILD)).strip()),
            (tr("Bed"), self.pd.MACHINE_SIZE), ("Klipper", version),
            (tr("Name"), socket.gethostname()), (tr("Address"), address),
            ("Wi-Fi", wifi)])

    # ---- filament ----

    def _menu_filament(self, back=None):
        back = back or (lambda: self._home_at(2))

        def flow(mode):
            return lambda: self._filament_flow(mode, back)
        self.show(Screen("menu", "filament", "load", [
            Row("back", "back", action=back),
            Row("load", "change", action=flow("change")),
            Row("load", "load", action=flow("load")),
            Row("unload", "unload", action=flow("unload")),
            Row("nozzle", "purge", note="10 mm", action=lambda: self._extrude(10)),
            Row("spool", "spool", more=True, action=lambda: self._menu_spools(
                lambda: self._menu_filament(back)))]))

    def _filament_cool(self):
        """Only switch the heater off if this menu switched it on."""
        if self.filament_heat and not self._job_active():
            self._run("M104 S0")
        self.filament_heat = False

    def _filament_flow(self, mode, back, temp=None, origin=None):
        """Load, unload or change: one screen with one bar for all steps."""
        origin = origin or (lambda: self._menu_filament(back))
        hot = self.pd.thermalManager["temp_hotend"][0]
        if temp is None and hot["target"] < self.pd.EXTRUDE_MINTEMP:
            rows = [Row("back", "back", action=origin)]
            for name, temps in self.presets:
                rows.append(Row("preheat", text=material_name(name),
                                note="%d\u00b0" % temps[0], action=lambda t=temps[0]:
                                self._filament_flow(mode, back, t, origin)))
            self.show(Screen("menu", "which", "load", rows))
            return
        # Parts of the bar for heating, unloading and loading
        warm, out, into = {"load": (.5, 0., .5), "unload": (.6, .4, 0.),
                           "change": (.35, .2, .45)}[mode]
        goal, cold = temp or hot["target"], min(hot["celsius"], 25.)
        screen = Screen("menu", mode, "load")

        def step(lines, rows=(), tick=None, badge=None):
            screen.lines, screen.rows, screen.sel = lines, list(rows), 0
            # Something to do for the user, or the printer works
            screen.badge = badge or ("info" if rows else "wait")
            screen.tick = tick
            self._wake()
            self.refresh()

        def cancel():
            self._filament_cool()
            origin()

        def finish():
            self._filament_cool()
            if mode == "change" and self.spool:
                self._menu_spools(back)
            else:
                back()

        def move(line, moves, first, share, then):
            """Run (length, speed) moves while the bar follows the clock."""
            commands, needed = [], .5
            for length, speed in moves:
                needed += abs(length) * 60. / speed
                while abs(length) > .01:
                    part = max(-25., min(25., length))
                    commands.append("G1 E%.2f F%d" % (part, speed))
                    length -= part
            begun = self._now()

            def tick():
                screen.part = first + share * min(1., (self._now() - begun) / needed)

            def done():
                if self.screen is screen:
                    screen.part = first + share
                    then()
            step([line], tick=tick)
            tick()
            self._run("\n".join(["SAVE_GCODE_STATE NAME=_e3v3se_ui", "M83"]
                                + commands
                                + ["RESTORE_GCODE_STATE NAME=_e3v3se_ui", "M400"]),
                      done)

        def heating():
            screen.lines = [tr("Heating the nozzle"), tr("%d\u00b0 of %d\u00b0") % (
                hot["celsius"], goal)]
            screen.part = max(screen.part, warm * max(0., min(1., (
                hot["celsius"] - cold) / max(1., goal - cold))))
            if hot["celsius"] >= goal - 3 and hot["target"] >= goal - 3:
                screen.part = warm
                (insert if mode == "load" else unload)()

        def unload():
            move(tr("Unloading the filament"), [(10., 300), (-self.unload_length - 10., 1500)],
                 warm, out, insert if mode == "change" else pulled)

        def pulled():
            step([tr("Pull the filament out.")], [
                Row("load", "load", action=lambda: self._filament_flow("load", back)),
                Row("ok", "done", action=finish)], badge="done")

        def insert():
            self._sound("ask")
            step([tr("Pull the old filament out and push the new one in until it stops.")
                  if mode == "change" else
                  tr("Push the filament in until it stops, then continue.")], [
                Row("load", "continue", action=load), Row("back", "cancel", action=cancel)])

        def load():
            move(tr("Loading the filament"), [(self.load_length, 300)], warm + out, into,
                 loaded)

        def more():
            move(tr("Loading the filament"), [(20., 300)], .8, .2, loaded)

        def loaded():
            step([tr("Is the new color coming out clean?")], [
                Row("ok", "done", action=finish), Row("load", "more", action=more)])

        screen.part = 0.
        step([tr("Heating the nozzle")], [Row("back", "cancel", action=cancel)], heating, "heat")
        if temp is not None:
            self.filament_heat = True
            self._run("M104 S%d" % temp)
        self.show(screen)
        heating()

    # ---- spools ----

    def _menu_spools(self, back):
        screen = Screen("menu", "spool", "spool", [
            Row("back", "back", action=back)], [tr("Asking Spoolman")])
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
                screen.lines = [tr("No spools found.")]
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
                    "spool", text=name,
                    note=tr("In use") if spool["id"] == active else "" if left is None else "%d g" % left,
                    swatch=None if color is None else rgb(*color), action=lambda n=spool["id"]: choose(n)))
            self.show(Screen("menu", "spool", "spool", rows))
        self._background(lambda: self._fetch("/server/spoolman/proxy", {
            "request_method": "GET", "path": "/v1/spool"}), loaded)

    # ---- saving ----

    def _ask_save(self, lines, script, back, head=None, tiles=None):
        self._wake()

        def save():
            waiting = Screen("menu", "wait", "save", lines=[
                tr("Saving"), tr("Klipper restarts now.")])
            waiting.badge = "save"
            self.show(waiting)
            self._run(script)
        screen = Screen("menu", "save", "save", [
            Row("back", "later", action=back),
            Row("save", "savenow", action=save)], lines)
        screen.head, screen.tiles = head, tiles and (lambda: tiles)
        self.show(screen)

    def _save_z(self):
        offset = self._status("gcode_move")["homing_origin"][2]
        if self._job_active():
            self.save_z = offset
            self.show_popup(tr("You will be asked to save the Z offset when the "
                            "print is finished."))
        else:
            self._ask_save_z(offset)

    def _ask_save_z(self, offset):
        if abs(offset) < 0.0005:
            self.show_popup(tr("Nothing to save: the Z offset is not changed."))
            return
        commands = self.gcode.ready_gcode_handlers
        apply = "Z_OFFSET_APPLY_PROBE"
        if apply not in commands and "Z_OFFSET_APPLY_ENDSTOP" in commands:
            apply = "Z_OFFSET_APPLY_ENDSTOP"
        tiles, settings = [(tr("change"), "%+.3f" % offset)], (
            self._status("configfile").get("settings") or {})
        for name in ("probe", "bltouch", "cr_touch"):
            before = (settings.get(name) or {}).get("z_offset")
            if before is not None and apply.endswith("PROBE"):
                before = float(before)
                tiles = [(tr("before"), "%.3f" % before)] + tiles + [
                    (tr("new"), "%.3f" % (before - offset))]
                break
        self._ask_save([tr("Klipper restarts to save it.")],
                       "SET_GCODE_OFFSET Z=%.3f\n%s\nSAVE_CONFIG" % (offset, apply),
                       self.Goto_MainMenu, tr("Save the Z offset?"), tiles)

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
            self.show_popup(tr("The layers of this file are not available."))
            return
        now = self._layer(movie)
        if now + 2 >= len(movie.layers):
            self.show_popup(tr("The print is almost finished."))
            return
        screen = Screen("pick", "tune", "print")
        screen.path, screen.first = path, now + 1
        screen.scrub = now + 1
        self.show(screen)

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
            rows.append(Row("print", text=tr("Remove this pause") if planned else
                            tr("Pause before layer %d") % (layer + 1), action=toggle))
        rows.append(Row("ok", "done", action=lambda: resume(None)))
        self.show(Screen("menu", tr("Layer %d") % (layer + 1), "print", rows))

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
        self.show(Screen("menu", "gone", "skip", [
            Row("back", "back", action=self._menu_skip),
            Row("gone", "gone", action=skip)],
            [tr("Stop printing \"%s\"? This cannot be undone.") % part_name(part)]))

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
            rows.append(Row("e", text=tr("Pressure adv."), value=Value(
                lambda: self._status("extruder")["pressure_advance"],
                lambda v: self._run("SET_PRESSURE_ADVANCE ADVANCE=%.3f" % v),
                .001, .01, 0., 1., "%.3f")))
        if self.movie[1] and self.movie[0] == self.pd.file_name:
            rows.append(Row("print", text=tr("Pause at a layer"), more=True,
                            action=self._pick_layer))
        self.show(Screen("menu", "tune", "tune", rows))

    def _menu_files(self, subdir="", current=None):
        """`current`: the file or folder to start with, else the newest one."""
        self.subdir = subdir
        card = self.printer.lookup_object("virtual_sdcard", None)
        files = [f[0] for f in card.get_file_list(True)] if card else []
        folders, names = collections.Counter(), []
        for path in files:
            if path.startswith(subdir):
                name, sep, rest = path[len(subdir):].partition("/")
                if sep:
                    folders[name] += 1
                else:
                    names.append(name)
        if subdir:
            parent = subdir.rstrip("/").rpartition("/")[0]
            parent = parent + "/" if parent else ""
            rows = [Row("back", "back", action=lambda: self._menu_files(
                parent, subdir.rstrip("/").rpartition("/")[2]))]
        else:
            rows = [self._back(0)]
        for name in sorted(folders, key=str.lower):
            rows.append(Row("folder", text=name, more=True,
                            action=lambda n=name: self._menu_files(subdir + n + "/")))
            rows[-1].count = folders[name]
        root = card.sdcard_dirname if card else ""

        def age(name):
            try:
                return -os.path.getmtime(os.path.join(root, subdir + name))
            except OSError:
                return 0
        by_name = self.settings["sort"] == "name"

        def file_row(path):
            row = Row("print", text=self._job_name(path),
                      action=lambda: self._menu_start(path))
            row.path, row.stamp = path, age(path[len(subdir):])
            return row
        rows += [file_row(subdir + name) for name in sorted(names, key=lambda n: (
            0 if by_name else age(n), n.lower()))]
        if not subdir and self.last_print in files:
            # What was printed last comes first, wherever it is
            rows = [row for row in rows if row.path != self.last_print]
            rows.insert(1, file_row(self.last_print))
        screen = Screen("menu", "files", "folder", rows)
        screen.card = bool(files)
        if not files:
            screen.lines = [tr("No files found.")]
        places = [n for n, row in enumerate(rows) if current is not None
                  and current in (row.path, row.text if row.more else None)]
        screen.sel = places[0] if places else min(1, len(rows) - 1)
        self.show(screen)

    def _menu_start(self, path):
        def begin():
            self._run('SDCARD_PRINT_FILE FILENAME="%s"' % path)
            self.show(self._starting(path))

        def start():
            if not self._wrong_filament(screen.info):
                begin()
                return
            again = lambda: self._menu_start(path)
            self.show(Screen("menu", "material", "info", [
                Row("load", "swap", action=lambda: self._filament_flow(
                    "change", again, origin=again)),
                Row("print", "print", action=begin),
                Row("back", "back", action=again)], [
                    tr("The file is for %s, the spool is %s.") % (
                        screen.info["type"], " ".join(t for t in (
                            self.spool["material"], self.spool["name"]) if t))]))
        screen = Screen("start", "start", "print", [
            Row("print", text=tr("Print"), action=start), Row("print", text=tr("Layers")),
            Row("back", "back", action=lambda: self._menu_files(self.subdir, path))])
        self._movie(path)
        screen.path, screen.info = path, self._file_info(path)
        self.show(screen)

    def _wrong_filament(self, info):
        return bool(self.spool) and not same_material(
            info.get("type", ""), self.spool["material"])

    def _starting(self, path):
        screen = Screen("begin", "wait", "print")
        screen.path = path
        return screen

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
            info["seconds"] = seconds(match.group(1))
        else:
            match = re.search(r"^;TIME:(\d+)", text, re.M)
            if match:
                info["seconds"] = int(match.group(1))
        match = re.search(r"^; *filament_type *= *([^\s;,]+)", text, re.M)
        if match:
            info["type"] = match.group(1).strip('"')[:8]
        match = re.search(r"filament used \[g\] *= *([\d.]+)", text)
        if match:
            info["grams"] = float(match.group(1))
        match = re.search(r"^; *layer_height *= *([\d.]+)", text, re.M | re.I)
        if not match:
            match = re.search(r"^;Layer height: *([\d.]+)", text, re.M)
        if match:
            info["layer"] = match.group(1) + " mm"
        return info

    def _getting_ready(self):
        return self.start is not None and self.pd.status == "printing"

    def _can_stop(self):
        """Always the same, whoever started what: a macro or Mainsail, too."""
        # Holding the knob saves the position while the Z offset is measured
        return self.started and self.checkkey != self.ManualProbeProcess and (
            self.screen.kind not in ("rotate", "link", "commands", "speed"))

    def _begin_hold(self):
        """Count down while the knob is held, then stop."""
        self._wake()
        self.popups.dismiss()
        self.hold = hold = [3]
        self._sound("hold")

        def count(eventtime):
            if self.hold is not hold:
                return
            if not self._can_stop():
                self._release()
                return
            hold[0] -= 1
            if hold[0]:
                self._sound("hold")
                self.reactor.register_callback(count, eventtime + HOLD_STEP)
                self.refresh()
            else:
                self.hold = None
                self._emergency_stop()
        self.reactor.register_callback(count, self._now() + HOLD_STEP)
        self.refresh()

    def _release(self):
        if not self.hold:
            return
        self.hold = None
        self.drawn.pop("hold", None)
        if self.screen.kind == "print" or self.screen.kind == "view" and self.screen.page < 2:
            self.drawn["row", "mode"] = "hold"
            self.refresh()
        else:
            self.show(self.screen)

    def _draw_hold(self):
        x, y, w, h = self.ROW
        self._box(x, y, w, h, ORANGE)
        self._print_text(x + 14, y + (h - 48) // 2, str(self.hold[0]), "huge", BLACK, ORANGE)
        for dy, text, font in ((10, tr("Emergency stop"), "text"),
                               (38, tr("Release to cancel"), "small")):
            self._print_text(x + 60, y + dy, fit(text, font, w - 68), font, BLACK, ORANGE)

    def _emergency_stop(self):
        """Stop at once, for the time when the start macro runs.

        CANCEL_PRINT would wait until the macro has finished. The mainboard takes
        no commands for the display or from the knob afterwards, so the message
        is drawn first and Klipper is restarted without asking.
        """
        if self.stopping:
            return
        self.stopping = True
        latest = self._now() + STOP_LIMIT

        def restart(eventtime):
            self.gcode.request_restart("firmware_restart")

        def stop(eventtime):
            global STOPPED
            if self.lcd.running and eventtime < latest:
                self.reactor.register_callback(stop, eventtime + .005)
                return
            STOPPED = self.lcd.closed = True
            self.lcd.clear()
            try:
                self.printer.invoke_shutdown("Emergency stop on the display")
            finally:
                self.reactor.register_callback(restart, self._now() + 1.)
        self.reactor.register_callback(stop, self._now() + .005)
        self.show(Screen("menu", "wait", "stop", lines=[
            tr("Stopped"), tr("Klipper restarts.")]))

    def _menu_stop(self):
        if self._getting_ready():
            self._emergency_stop()
            return

        def temperatures():
            heat = self._heaters()
            return [(tr(LABELS[name]), "%d\u00b0" % heat[name][0]) for name in ("nozzle", "bed")]

        def progress():
            percent, elapsed = self._job()
            left, layer = self._seconds_left(elapsed), self._layer_text("%d/%d")
            return [(tr("printed"), "%d%%" % percent)] + (
                [(tr("Layer"), layer)] if layer else []) + (
                [(tr("left"), short_time(left))] if left is not None else [])

        def stop():
            self._run("CANCEL_PRINT")
            waiting = Screen("menu", "wait", "stop", lines=[
                tr("Stopping"), tr("The printer finishes its last moves."),
                tr("Let the print cool down before you take it off.")])
            waiting.tiles = temperatures
            self.show(waiting)
        screen = Screen("menu", "stop", "stop", [
            Row("back", "keep", action=self.Goto_MainMenu),
            Row("stop", "stop", action=stop)],
            [tr("This cannot be undone.")])
        screen.tiles, screen.warn = progress, True
        screen.sub = self._job_name(self.pd.file_name)
        self.show(screen)

    def show_popup(self, message="", title="message", badge="info"):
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
        screen = Screen("menu", title, "info", [Row("ok", "ok", action=close)],
                        str(message).split("\n"))
        screen.previous, screen.badge = previous, badge
        screen.help = badge == "error" or title == "halted"
        if badge == "error":
            screen.head = tr("Error")
        if title == "halted":
            screen.badge = None
        self._wake()
        if badge in ("error", "warn"):
            self._sound(badge)
        self.show(screen)

    def _sound(self, name):
        level = self.settings["sounds"]
        if self.beeper is None or level == "off" or level != "all" and name in CLICKS:
            return
        try:
            self.beeper.play(SOUNDS[name], name not in CLICKS)
        except Exception:
            logging.exception("e3v3se_ui: no sound")

    def cmd_M300(self, gcmd):
        """A beep for macros: M300 P<milliseconds>, the tone S is always the same."""
        length = min(2000, gcmd.get_int("P", 100, minval=0))
        if length and gcmd.get_float("S", 1.) and self.settings["sounds"] != "off":
            self.beeper.play((length,))

    def cmd_SOUND_TEST(self, gcmd):
        """Every sound, or ten times a click with a length of your choice."""
        length = gcmd.get_int("CLICK", 0, minval=0, maxval=100)
        sounds = [("click", (length,))] * 10 if length else list(SOUNDS.items())
        sounds.reverse()

        def step(eventtime):
            name, lengths = sounds.pop()
            if not length:
                gcmd.respond_info(name)
            self.beeper.play(lengths)
            if sounds:
                self.reactor.register_callback(
                    step, self._now() + sum(lengths) / 1000. + (.15 if length else .8))
        self.reactor.register_callback(step)

    def _wake(self):
        self.last_input = self._now()
        self.intro = None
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
                           ("text", "fidget-bar, 47 min"),
                           ("small", "Ends 21:19, layer 30/76, 215\u00b0"),
                           ("large", "Filament")):
            height, width = FONTS[font][1], text_width(text, font)
            self._print_text(8, y, text, font, GREY if font == "small" else WHITE)
            # The line belongs right behind the last letter
            self.lcd.draw_rectangle(1, ORANGE, 8 + width, y, 9 + width,
                                    y + height - 1)
            y += height + 4
        self.lcd.draw_rectangle(1, ORANGE, 8, y, 231, y + 29)
        self._print_text(18, y + 4, "Speed", "text", BLACK, ORANGE)
        self._print_text(222 - text_width("115%", "text"), y + 4, "115%", "text",
                    BLACK, ORANGE)
        y += 34
        self._print_text(8, y, "67", "huge")
        x = 8 + text_width("67", "huge")
        self._print_text(x + 3, y + 2, "%", "title", GREY)
        self.lcd.draw_rectangle(1, ORANGE, x, y, x + 1, y + 47)
        self._print_text(130, y + 14, "Click: back", "small", GREY)

    def _display_answer(self, data):
        if self.answer is not None:
            self.answer += bytes(data)
            while self.answer.count(b"OK") > len(self.answers):
                self.answers.append(self._now())

    def cmd_TIMING(self, gcmd):
        """Draw things and ask the display after each one when it is done."""
        if self._job_active():
            raise gcmd.error("Not while printing")
        self._wake()
        self.show(Screen("speed", "wait", "info"))
        self.lcd.dirty = False
        tail, end = bytes(self.lcd.data_frame_tail), struct.pack(">BB", 0xAA, 0)
        letters = "Case_PLA_1h27m_butterfly"

        def text(font, words=letters):
            return struct.pack(">BBHHBBBHH", 0xAA, 0x98, 8, 60, 0, 0x40, font,
                               WHITE, BLACK) + words.encode()

        def fill(w, h):
            return struct.pack(">BB4H", 0xAA, 0x5B, 4, 50, 3 + w, 49 + h)
        x, y = 20, 60
        cases = [
            ("text, small plain letters", text(0)),
            ("text, old smooth letters", text(1)), ("text, small", text(2)),
            ("text, menu", text(3)), ("text, menu, 12 letters", text(3, letters[:12])),
            ("text, menu, 6 letters", text(3, letters[:6])),
            ("text, large, 6 letters", text(4, letters[:6])),
            ("text, 2 huge digits", text(5, "88")),
            ("area 200 x 32", fill(200, 32)), ("area 200 x 150", fill(200, 150)),
            ("12 small areas", struct.pack(">BBH", 0xAA, 0x09, ORANGE) + b"".join(
                bytes((x + 9 * n, y, 4, 4)) for n in range(12)))]
        for name in ("tile_print", "tile_macros"):
            if name in IMAGES:
                lib, pic = IMAGES[name]
                cases.append(("picture " + name[5:], struct.pack(
                    ">BBHHBBH", 0xAA, 0x97, x, y, lib, 1, pic)))
        pause, lines = self.reactor.pause, []
        self.answer = b""
        try:
            while self.lcd.running:
                pause(self._now() + .05)
            pause(self._now() + .5)
            def ask(message, count):
                """Seconds until each of the answers, or None."""
                pause(self._now() + .07 + random.random() * .05)
                self.answer, self.answers, begun = b"", [], self._now()
                # The bridge takes 57 bytes at once
                for n in range(0, len(message), 48):
                    self.serial_bridge.write(message[n:n + 48])
                while len(self.answers) < count and self._now() < begun + 1.:
                    pause(self._now() + .001)
                return [t - begun for t in self.answers] if len(
                    self.answers) >= count else None

            waits = [w for w in (ask(end + tail, 1) for _ in range(20)) if w]
            if len(waits) < 10:
                lines.append("no answer")
                cases = []
            else:
                lines.append("answer after %.1f ms (%.0f to %.0f)" % tuple(
                    1000. * t for t in (sum(w[0] for w in waits) / len(waits),
                                        min(waits)[0], max(waits)[0])))
            # The display looks for commands only every 50 ms, but then works through
            # all that wait. So a long text comes first, and all the rest arrives
            # while it is drawn. What counts is the time between two answers.
            before = text(3) + tail + end + tail
            for name, frame in cases:
                times = [w[1] - w[0] for w in (ask(
                    before + frame + tail + end + tail, 2) for _ in range(16)) if w]
                if len(times) < 8:
                    lines.append("%s: no answer (%d of 16)" % (name, len(times)))
                    continue
                times.sort()
                times = times[2:-2]
                lines.append("%s: %.1f ms" % (name, sum(times) / len(times) * 1000.))
        finally:
            self.answer = None
            self.Goto_MainMenu()
        gcmd.respond_info("Speed of the display\n" + "\n".join(lines))

    def cmd_IMAGE_TEST(self, gcmd):
        """Draw a grey picture with rectangles and measure the time."""
        if self._job_active():
            raise gcmd.error("Not while printing")
        levels = gcmd.get_int("GREYS", 8, minval=2, maxval=16)
        # More than 16 would fill the memory of the display in a large picture
        most = gcmd.get_int("RECTS", 11, minval=1, maxval=16)
        path = os.path.expanduser(gcmd.get("FILE", "~/picture.pgm"))
        try:
            with open(path, "rb") as f:
                rows = read_pgm(f.read(100000), levels)
        except (OSError, ValueError) as e:
            raise gcmd.error("%s: %s" % (path, e))
        base, parts = picture_rects(rows)
        self._wake()
        self.show(Screen("speed", "wait", "info"))
        self.lcd.dirty = False
        pause, x, y = self.reactor.pause, 40, 40

        def grey(level):
            value = level * 255 // (levels - 1)
            return rgb(value, value, value)
        try:
            while self.lcd.running:
                pause(self._now() + .05)
            pause(self._now() + .3)
            self.answer, self.answers, begun = b"", [], self._now()
            self.lcd.fast_fill(grey(base), [
                (x, y, x + len(rows[0]) - 1, y + len(rows) - 1)])
            for level, rects in sorted(parts.items()):
                self.lcd.fast_fill(grey(level), [
                    (x + a, y + b, x + c, y + d) for a, b, c, d in rects], most)
            self.lcd.raw(0)  # the display answers when it gets there
            while not self.answers and self._now() < begun + 15.:
                pause(self._now() + .005)
            took = "%.2f s" % (self.answers[0] - begun) if self.answers else "no answer"
        finally:
            self.answer = None
        gcmd.respond_info("%d rectangles, %d greys, %d in one command: %s" % (
            sum(map(len, parts.values())), levels, most, took))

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
        if self.stopping:
            return
        if key == "release":
            self._release()
        if key in ("press", "release") or self.hold:
            return
        if key == "long_click" and self._can_stop():
            self._begin_hold()
            return
        self.marquee = 0
        if self.popups.text is not None:
            self.popups.dismiss()
        asleep = self.is_dimmed or self.screen.kind == "timeleft"
        self._wake()
        if key == "click":
            self._sound("click")
        try:
            if asleep:
                if self.screen.kind == "saver":
                    before = self.screen.previous
                    if before is not None and before.lines and before.rows:
                        self.show(before)  # a question still needs its answer
                    else:
                        self.Goto_MainMenu()
                elif self.screen.kind == "timeleft":
                    self.Goto_MainMenu()
                return
            if self.checkkey in (self.ManualProbeProcess, self.IconFinder):
                if key != "click":
                    self._sound("turn")
                super().key_event(key, eventtime)
            elif key == "click":
                self._click()
            elif key in ("up", "fast_up", "down", "fast_down"):
                place = self._place()
                self._turn(-1 if key.endswith("up") else 1, key.startswith("fast"))
                if self._place() != place:
                    self._sound("turn")
        except self.printer.command_error as e:
            self.show_popup(str(e), badge="error")
        except Exception:
            logging.exception("e3v3se_ui: input failed")

    def _place(self):
        """Where the knob is, it makes no sound at the end of a list."""
        s = self.screen
        return s.kind, s.page, s.sel, s.edit, s.scrub

    def _turn(self, direction, fast):
        s = self.screen
        if s.kind == "view":
            page = max(0, min(PAGES - 1, s.page + direction))
            if page != s.page:
                self._set_page(page)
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
            count = {"home": 6, "print": 3, "done": 2}.get(s.kind, len(s.rows))
            if s.kind == "skip":
                count = len(s.parts) + 1
            s.sel = max(0, min(count - 1, s.sel + direction))
        self.refresh()

    def _click(self):
        s = self.screen
        if s.kind == "home":
            (self._menu_files, self._menu_preheat, self._menu_filament,
             self._menu_control, self._menu_settings, self._menu_macros)[s.sel]()
        elif s.kind == "view":
            self._switch("print")
        elif s.kind == "done":
            if s.sel == 0:
                self._menu_start(s.path)
            else:
                self.Goto_MainMenu()
        elif s.kind == "start" and s.sel == 1:
            if not (self.movie[0] == s.path and self.movie[1]):
                return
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
        global STOPPED
        if self.stopping:
            return
        self.pd.update_variable()
        status, last = self.pd.status, self.last_status
        if not self.started:
            self.started = True
            # Idle time counts from now, not from the start of the computer. The
            # display may still be dark from before a restart of Klipper
            self.is_dimmed = True
            self._wake()
            self.last_status = status
            self.Goto_MainMenu()
            if STOPPED:
                STOPPED = False
                self.show_popup("\n".join((
                    tr("The heaters are off."),
                    tr("Look at the nozzle before you start again."))), "halted")
        elif status != last:
            self.last_status = status
            self._wake()
            if status in ("paused", "complete"):
                self._sound("pause" if status == "paused" else "done")
            if status != "paused":
                self.paused_at = None
            if status in ("complete", "cancelled", "error") and self.gate:
                self.gate.targets = {}
            if status == "printing" and last != "paused":
                self.progress = 0
                self.last_print = self.pd.file_name or self.last_print
                self._begin_start()
                self.Goto_MainMenu()
            elif status == "paused" and self.screen.kind in ("view", "timeleft"):
                self._switch("print")
            elif status == "complete":
                self._show_done()
            elif status == "error":
                self.Goto_MainMenu()
                self.show_popup(self._status("print_stats").get("message")
                                or tr("Print failed."), badge="error")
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
        if self.probing and self.is_manual_probe_active():
            self.probing = "begun"
        elif self.probing == "begun":
            self.probing = False
            if self._status("configfile").get("save_config_pending"):
                self._ask_save([tr("Klipper restarts to save the new Z offset.")],
                               "SAVE_CONFIG", self.Goto_MainMenu)
        close, s = self.settings["close"], self.screen
        if (close and s.kind == "menu" and s.edit is None and s.tick is None
                and not s.lines and self._now() - self.last_input > close):
            self.Goto_MainMenu()
        if self.screen.kind == "print" and status == "printing" and (
                self._now() - self.last_input > CONTROLS_TIMEOUT):
            self._switch("view")
        self._poll_spool()
        self._poll_last()
        self.ticks += 1
        self.marquee += 1
        if self.ticks % 4 == 1:
            self.history.append((
                self.pd.thermalManager["temp_hotend"][0]["celsius"],
                self.pd.thermalManager["temp_bed"]["celsius"]))
            self.exact.append([(status.get("temperature", 0.), status.get("target", 0.))
                               for status in (self._status("extruder"),
                                              self._status("heater_bed"))])
        if self.screen.tick is not None:
            self.screen.tick()
        idle = self._now() - self.last_input
        if (self.settings["dim"] and idle >= self.settings["dim"] and not self.is_dimmed
                and status != "printing" and self.checkkey == self.MainMenu
                and self.screen.title != "wait"
                and (self.screen.rows or self.screen.kind != "menu")):
            self.lcd.set_backlight_brightness(5)
            self.is_dimmed = True
            if self.settings["clock"] and not self._job_active():
                screen = Screen("saver", "main", "home")
                screen.previous = self.screen
                self.show(screen)
        if self.screen.kind == "timeleft":
            # At the end of a print, _show_done() takes over
            if status == "printing" and (idle < self.settings["dim"]
                                         or self.popups.ready(self._now())):
                self.Goto_MainMenu()
        elif (self.settings["left"] and self.settings["dim"]
                and idle >= self.settings["dim"] and status == "printing"
                and self.checkkey == self.MainMenu and self.screen.kind == "view"
                and self._printing_yet() and not self.popups.ready(self._now())):
            self.show(Screen("timeleft", "printing", "print"))
        if self.checkkey != self.IconFinder:
            self.refresh()

    def _show_done(self):
        """Wait a moment: commands got damaged right at the end of a print."""
        def ready(eventtime):
            if self.pd.status == "complete" and self.last_status == "complete":
                screen = Screen("done", "done", "ok")
                screen.sel = 1
                screen.path = self._status("print_stats").get("filename")
                self.show(screen)
        reactor = self.printer.get_reactor()
        reactor.register_callback(ready, reactor.monotonic() + SETTLE_TIME)


class WideUI(E3v3seUI):
    """The display turned by 90 degrees, with the knob on the right."""
    LAYOUT, W, H, COLS, ROWS = "sideways", 320, 240, 38, 6
    NAME_Y, ASK_Y = 164, 24
    STAGE_W, STAGE_H = 164, 164
    INFO, ROW = (162, 6, 152, 152), (6, 162, 308, 72)
    HEAT, HEAT_COLUMNS, HEAT_X = (6, 6, 308, 152), 112, 74
    PLOT, MESH = (48, 40, 224, 84), (2, 38, 218, 60)
    SAVER_Y = 66
    CARD, CARD_ROWS = (6, 38, 118, 196), (128, ROW_Y, 6)


LAYOUTS = {"upright": E3v3seUI, "sideways": WideUI}


def load_config(config):
    ui = config.getchoice("layout", LAYOUTS, "upright")(config)
    config.get_printer().add_object("e3v3se_display", ui)
    return ui
