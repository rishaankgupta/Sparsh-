#!/usr/bin/env python3
"""
Sparsh v2.2: parametric CAD for every 3D-printed part (CadQuery 2.8).

    python sparsh_cad.py           -> out/stl, out/step, out/ref, out/*.json
    python sparsh_cad.py --small   -> only the small parts (fast)

Stack (bottom to top): shell (floor, walls, posts) -> circuit boards -> FRAME (printed
upside down, holds everything up between the keys) -> TOP SHEET (flat 3 mm plate printed
face up; every raised mark, including the number signs, is printed on its top).
Screws (M2 x 10, self-tapping) go in from below: floor -> board -> frame -> sheet.
The right edge carries the headphone jack, the two volume buttons and the USB-C port.

Coordinates: origin at the board's front-left bottom corner; x right, y away from the child,
z up; millimetres. Values from datasheets are marked DS, my estimates ASSUMED.
"""
import json
import math
import os
import sys

import cadquery as cq

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
SQ2 = math.sqrt(2.0)

# =============================================================== board and stack
BOARD_W, BOARD_H = 277.0, 161.0
CASE_TOP = 12.5                     # board surface height = case thickness
WALL, FLOOR = 2.0, 1.6
CORNER_R, BOARD_CUT = 6.0, 12.0     # outside corner radius, cut corner at the back left
SHEET_T = 3.0                       # top sheet thickness
SHEET_UNDER = CASE_TOP - SHEET_T    # 9.5: sheet underside = frame top
SHEET_GAP = 0.2                     # sheet edge to wall
LEDGE_W = 1.2                       # shell ledge under the sheet edge
WEB_T = 1.0                         # frame web under the sheet
WEB_UNDER = SHEET_UNDER - WEB_T     # 8.5
FLANGE_GAP = 0.2                    # key/cap flange to sheet underside at rest

SPLIT = True                        # False if your bed is at least 280 x 165 mm
X_TOP_SPLIT = 156.4                 # sheet and frame (gaps in every row)
X_SHELL_SPLIT = 140.0               # shell (offset, so each layer bridges the other's seam)
SPLICE_Y = (34.5, 140.0)

# =============================================================== bought parts
PCB_T = 1.6
PCB_TOP = 4.5                       # all four boards
PCB_BOT = PCB_TOP - PCB_T           # 2.9 (1.3 mm under it for trimmed pins)
TACT_H, TACT_BODY_H, TACT_ACT_D = 4.3, 3.5, 3.5     # 6x6x4.3 tact switch (DS)
TACT_TRAVEL = 0.35                  # max travel (DS: 0.25 +-0.1)
LATCH_BODY, LATCH_BODY_H = 5.8, 5.0                  # PB-22E60 7.3 mm type (DS)
LATCH_H, LATCH_DROP, LATCH_STROKE = 7.3, 1.0, 1.9    # stem top, lock travel, total travel (DS)
LATCH_STEM = (2.9, 3.6)             # DS
SLIDE_TRAVEL = 2.0                  # per position (DS, C&K SS series)
SLIDE_FRAME = {2: (9.0, 3.6, 3.5), 3: (12.1, 3.5, 3.5)}   # DS
SLIDE_LEVER = (1.5, 1.5, 2.0)       # DS: 1.5 wide, 2 mm above the frame ("G2")
PICO = (160.0, 109.5, 211.0, 130.5, 4.2)   # Raspberry Pi Pico 51 x 21 (DS); height ASSUMED
PICO_USB_ROOM = 2.0                 # extra frame opening at the Pico's micro-USB end (+x): the
                                    # connector may stick out past the board edge (ASSUMED)
DFP = (120.0, 45.0, 140.0, 65.0, 3.6)      # DFPlayer Mini 20 x 20 (DS); height ASSUMED
CHG = (28.0, 17.0, 1.0, 3.2)        # TP4056 USB-C module L, W (DS ~28 x 17), PCB t, USB-C h
CHG_Y = 115.5                       # module centre y; it lies along x against the right wall
BAT = (62.0, 40.0, 5.0)             # 504060 LiPo incl. protection board (DS: 62 x 40 x 5)
BAT_BAY, BAY_IN = (10.4, 110.0), (66.0, 43.0)   # clear of the cut corner at the back left
BAY_TOP = 7.8                       # bay walls; cell top 6.9, +0.5 swelling, 0.4 spare
FOAM = 0.3
SPK_C, SPK_D, SPK_T = (254.0, 141.5), 28.0, 5.2      # 28 mm 8 ohm speaker (DS: 5.2 thick)
SPK_GRILLE_R = 11.0
SPK_TOP = WEB_UNDER - 0.1           # the web holds the speaker rim
SIDE_SW = (5.95, 7.3, 4.3)          # right-angle tact switch body: depth x, width y, height z
                                    # (DS: APEM PHAP5-10RA2T, 3.5 x 6 mm package, 160 gf)
SIDE_ACT = (1.4, 3.0, 1.6)          # actuator: length past the body (DS, "2T"), width (DS),
                                    # height (ASSUMED)
SIDE_AXIS = 2.5                     # actuator axis above the board (ASSUMED, scaled off the drawing)
SIDE_TRAVEL = 0.25                  # DS
SIDE_GAP = 0.15                     # volume cap to actuator at rest
JACK_BODY = (10.9, 12.0, 6.0)       # PJ-307 type 3.5 mm jack: length x, width y, height z
                                    # (DS: XKB PJ-307NX; height ASSUMED = collar diameter)
JACK_COLLAR = (6.0, 3.1)            # front collar diameter, length (DS)
JACK_PCB_T = 1.0                    # the jack sits on its own small board (1.0 mm FR4)
JACK_Y = 34.0                       # in the right edge, between the digits and the practice cell
AMP = (214.0, 136.0, 236.0, 151.0, 3.0)   # PAM8302 amplifier module on foam tape on the floor,
                                    # next to the speaker: x0, y0, x1, y1, height (ASSUMED,
                                    # Adafruit's board is 21.6 x 15.2 mm)

# =============================================================== layout
KEY_W, KEY_H, KEY_R, KEY_CUT = 12.0, 14.0, 1.8, 2.5
LET_X0, LET_PITCH = 14.0, 19.0
LET_ROWS = [("abcdefghij", 98.0), ("klmnopqrst", 76.0), ("uvwxyz", 54.0)]
DIG_X0, DIG_PITCH, DIG_Y = 21.0, 25.0, 15.0
NS_DX = -9.8                        # number sign centre, left of each digit key
RIDGE_Y = 38.0
PRAC_C, PRAC_PITCH, CAP_D = (222.0, 74.0), 18.0, 11.0
CHECK_C, CHECK_D = (259.0, 74.0), 20.0
SLIDER_Y = 120.0
SLIDERS = [("power", 98.0, 2), ("mode", 122.0, 2), ("set", 146.0, 3)]
SIDE_VOL = [("quieter", 89.0), ("louder", 100.0)]   # volume buttons in the right edge (y)
PARTS_ZONES = [(219.0, 111.0, 238.5, 129.5)]       # frame pocket for small parts on the
                                                   # controls board (MOSFETs etc.), <= 3.5 mm tall

PCB_L = (5.5, 44.0, 202.5, 107.5)   # letters (+ DFPlayer)
PCB_D = (9.0, 5.0, 254.0, 25.0)     # digits
PCB_P = (204.0, 43.0, 273.5, 105.0) # practice + CHECK + the two side volume switches
PCB_C = (88.0, 109.0, 240.0, 131.0) # controls: sliders, Pico, volume
PCBS = [PCB_L, PCB_D, PCB_P, PCB_C]

# =============================================================== key and caps
KEY_UP = 1.0
KEY_TOP = CASE_TOP + KEY_UP         # 13.5
FLANGE_W = 1.0
SOCKET_D_KEY = 0.35
KEY_ACT = PCB_TOP + TACT_H          # 8.8
KEY_BOTTOM = KEY_ACT - SOCKET_D_KEY # 8.45 -> flange 8.45 .. 9.3
FLANGE_TOP = SHEET_UNDER - FLANGE_GAP
GUIDE_CLEAR, HOLE_CLEAR = 0.3, 0.2
CAP_FL = 1.0                        # practice/CHECK/volume cap flange thickness
SL_L, SL_W, SL_UP, SL_FLANGE, SL_FL_T = 7.0, 5.0, 0.8, 1.2, 1.0
SL_BOTTOM = FLANGE_TOP - SL_FL_T    # 8.3
SL_REST = SL_BOTTOM - (PCB_TOP + 3.5)   # 0.3: a hard press lands on the switch frame
SC_L, SC_H, SC_PROUD, SC_FL, SC_FLY = 7.0, 4.0, 0.8, 0.8, 1.5   # volume cap: length (y), height
                                    # (z), proud of the wall, flange thickness, flange overhang
SC_X0 = BOARD_W - WALL - SC_FL      # 274.2: volume cap flange, inner face (at rest)
SIDE_SW_FRONT = SC_X0 - SIDE_GAP - SIDE_ACT[0]   # 272.65: switch body front face
SIDE_Z = PCB_TOP + SIDE_AXIS        # 7.0: volume button centre height

# =============================================================== dots and marks
DOT_A, DOT_H, DOT_S = 0.75, 0.7, 2.4
DOTS = "printed"                    # or "balls": 1.5 mm balls glued into 0.8 mm holes
BALL_HOLE_D, BALL_HOLE_DEPTH = 1.45, 0.8
MARK_H = 0.6                        # raised marks on the sheet (ridge, rings, bars)
PRAC_CUT = 6.0                      # cut corner of the practice-cell border (its dot-1 corner)

# =============================================================== logo
LOGO_FILE = os.path.join(HERE, "logo_outline.json")   # made by tools/make_logo_outline.py
LOGO_X, LOGO_BASE = 46.0, 133.0     # wordmark centre x, baseline y (top left, over the battery)
LOGO_H = 0.5                        # lower than the working marks (0.6) and the dots (0.7)
LOGO_BRAILLE = "sparsh"             # the name in Braille under it: uncontracted, lower case
BRAILLE_CELL, LOGO_BRAILLE_Y = 6.2, 124.0   # cell pitch (signage range 6.1-7.6), cell centre y

# =============================================================== screws
SCREW_PILOT, SCREW_CLEAR, SCREW_HEAD = 1.7, 2.3, 4.2
HEAD_SEAT = 1.5                     # counterbore depth from the bottom
SCREW_L = 10.0                      # M2 x 10
PILOT_TOP = HEAD_SEAT + SCREW_L + 0.2   # 11.7: 0.8 mm left under the touch surface
TOWER_D = 5.0

PAT = {"a": "1", "b": "12", "c": "14", "d": "145", "e": "15", "f": "124", "g": "1245",
       "h": "125", "i": "24", "j": "245", "k": "13", "l": "123", "m": "134", "n": "1345",
       "o": "135", "p": "1234", "q": "12345", "r": "1235", "s": "234", "t": "2345",
       "u": "136", "v": "1236", "w": "2456", "x": "1346", "y": "13456", "z": "1356"}
NUM_SIGN = "3456"
DIGITS = "1234567890"


def letter_keys():
    return [(ch, LET_X0 + LET_PITCH * i, y) for chars, y in LET_ROWS for i, ch in enumerate(chars)]


def digit_keys():
    return [(d, DIG_X0 + DIG_PITCH * i, DIG_Y) for i, d in enumerate(DIGITS)]


def sign_centres():
    return [(x + NS_DX, y) for _, x, y in digit_keys()]


def dot_xy(cx, cy, n, s=DOT_S):
    col, row = (0 if n <= 3 else 1), (n - 1) % 3
    return cx + (col - 0.5) * s, cy + (1 - row) * s


def practice_dots():
    return [(n, *dot_xy(*PRAC_C, n, PRAC_PITCH)) for n in range(1, 7)]


def bay_geometry():
    bx, by = BAT_BAY
    bw, bh = BAY_IN[0] + 2.4, BAY_IN[1] + 2.4
    ears = [(bx - 3.6, by + 4.0), (bx - 3.6, by + bh - 14.0),     # lower: clear of the cut corner
            (bx + bw + 3.6, by + 4.0), (bx + bw + 3.6, by + bh - 4.0)]
    return bx, by, bw, bh, ears


def slider_slot_len(n_pos):
    return SL_L + SLIDE_TRAVEL * (n_pos - 1)


# screw points: (x, y, kind) kind = "pcb" (through a board), "post" (shell post to 4.5),
# "ear" (battery bay ear post to BAY_TOP)
SCREWS = [(x, y, "pcb") for x, y in (
    (42.5, 87.0), (99.5, 87.0), (118.5, 87.0), (175.5, 87.0), (42.5, 65.0), (99.5, 65.0),
    (150.0, 56.0), (190.0, 56.0),
    (DIG_X0 + DIG_PITCH * 1 + 9.4, DIG_Y), (DIG_X0 + DIG_PITCH * 4 + 9.4, DIG_Y),
    (DIG_X0 + DIG_PITCH * 7 + 9.4, DIG_Y),
    (208.0, 47.0), (267.0, 47.0), (208.0, 101.0), (240.0, 101.0),
    (91.0, 112.0), (145.0, 112.0), (145.0, 127.5), (215.0, 112.0), (215.0, 128.0))]
SCREWS += [(x, y, "post") for x, y in (
    (95.0, 154.0), (150.0, 152.0), (205.0, 152.0), (270.5, 132.0), (6.0, 7.0), (270.0, 8.0))]
SCREWS += [(x, y, "ear") for x, y in bay_geometry()[4]]

# PCB support posts without screws (move them to match the real board layout)
PCB_POSTS = [(23.5, 87.0), (80.5, 87.0), (137.5, 87.0), (194.0, 87.0), (23.5, 65.0),
             (80.5, 65.0), (137.5, 65.0), (175.5, 50.0),
             (DIG_X0 + DIG_PITCH * 2 + 12.5, DIG_Y), (DIG_X0 + DIG_PITCH * 5 + 12.5, DIG_Y),
             (DIG_X0 + DIG_PITCH * 8 + 12.5, DIG_Y), (14.0, DIG_Y + 8.0),
             (222.0, 65.0), (222.0, 83.0), (245.0, 60.0), (245.0, 88.0),
             (110.0, 112.0), (110.0, 128.0), (134.0, 112.0), (134.0, 128.0), (185.0, 113.0)]


# ============================================================ 2D/3D helpers
def outline(wp, cx, cy, w, h, r, cut):
    """Closed outline: 3 rounded corners, cut top-left corner."""
    x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2
    s = math.sin(math.pi / 4)
    return (wp.moveTo(x0 + cut, y1).lineTo(x1 - r, y1)
            .threePointArc((x1 - r + r * s, y1 - r + r * s), (x1, y1 - r))
            .lineTo(x1, y0 + r)
            .threePointArc((x1 - r + r * s, y0 + r - r * s), (x1 - r, y0))
            .lineTo(x0 + r, y0)
            .threePointArc((x0 + r - r * s, y0 + r - r * s), (x0, y0 + r))
            .lineTo(x0, y1 - cut).close())


def key_prism(cx, cy, z0, z1, grow=0.0, w=KEY_W, h=KEY_H, r=KEY_R, cut=KEY_CUT):
    wp = cq.Workplane("XY").workplane(offset=z0)
    wp = outline(wp, cx, cy, w + 2 * grow, h + 2 * grow, max(r + grow, 0.3),
                 cut + grow * (2 - SQ2))
    return wp.extrude(z1 - z0)


def flange_prism(cx, cy, z0, z1, extra=0.0):
    """Key outline grown by FLANGE_W on the top and bottom edges only."""
    g = key_prism(cx, cy, z0, z1, grow=FLANGE_W + extra)
    lim = rbox(cx - KEY_W / 2 - extra, cy - 50, cx + KEY_W / 2 + extra, cy + 50, z0 - 1, z1 + 1)
    return g.intersect(lim)


def rbox(x0, y0, x1, y1, z0, z1, r=0.0):
    b = (cq.Workplane("XY").workplane(offset=z0)
         .center((x0 + x1) / 2, (y0 + y1) / 2).rect(x1 - x0, y1 - y0).extrude(z1 - z0))
    if r > 0:
        b = b.edges("|Z").fillet(r)
    return b


def cyl(x, y, d, z0, z1):
    return cq.Workplane("XY").workplane(offset=z0).center(x, y).circle(d / 2).extrude(z1 - z0)


def soft_top(wp, r):
    try:
        return wp.faces(">Z").edges().fillet(r)
    except Exception:
        return wp


def dome(x, y, z, a=DOT_A, h=DOT_H):
    R = (a * a + h * h) / (2 * h)
    zc = h - R
    ang = math.atan2(a, -zc) / 2
    mid = (R * math.sin(ang), zc + R * math.cos(ang))
    prof = (cq.Workplane("XZ").moveTo(0, 0).lineTo(a, 0)
            .threePointArc(mid, (0, h)).close().revolve(360, (0, 0, 0), (0, 1, 0)))
    return prof.translate((x, y, z))


def fuse_all(base, parts):
    """Union with every part passed as a separate tool (overlapping tools are fine)."""
    if not parts:
        return base
    return cq.Workplane("XY").newObject([base.val().fuse(*[p.val() for p in parts]).clean()])


def cut_all(base, tools):
    if not tools:
        return base
    return cq.Workplane("XY").newObject([base.val().cut(*[t.val() for t in tools]).clean()])


def add_dots(solid, cx, cy, z, dots):
    tools = []
    for ch in str(dots):
        x, y = dot_xy(cx, cy, int(ch))
        if DOTS == "balls":
            tools.append(cyl(x, y, BALL_HOLE_D, z - BALL_HOLE_DEPTH, z + 0.01))
        else:
            tools.append(dome(x, y, z - 0.01, h=DOT_H + 0.01))
    return cut_all(solid, tools) if DOTS == "balls" else fuse_all(solid, tools)


def board_outline(z0, z1, inset):
    W, H = BOARD_W - 2 * inset, BOARD_H - 2 * inset
    r = max(CORNER_R - inset, 0.5)
    cut = max(BOARD_CUT - inset * (2 - SQ2), 1.0)
    wp = cq.Workplane("XY").workplane(offset=z0)
    return outline(wp, BOARD_W / 2, BOARD_H / 2, W, H, r, cut).extrude(z1 - z0)


def ring_cut(cx, cy, w, h, width, z0, z1, r, cut):
    """Ring that follows `outline`: 3 rounded corners and a cut top-left corner."""
    outer = outline(cq.Workplane("XY").workplane(offset=z0), cx, cy, w, h, r, cut)
    inner = outline(cq.Workplane("XY").workplane(offset=z0 - 0.1), cx, cy, w - 2 * width,
                    h - 2 * width, max(r - width, 0.3), cut - width * (2 - SQ2))
    return outer.extrude(z1 - z0).cut(inner.extrude(z1 - z0 + 0.2))


def logo_wordmark():
    """Raised "Sparsh" wordmark (Nunito ExtraBold outlines from logo_outline.json)."""
    data = json.load(open(LOGO_FILE))
    z0, parts = CASE_TOP - 0.01, []
    for poly in data["polygons"]:
        pts = [(LOGO_X + x, LOGO_BASE + y) for x, y in poly["outer"][:-1]]
        letter = cq.Workplane("XY").workplane(offset=z0).polyline(pts).close().extrude(LOGO_H + 0.01)
        for hole in poly["holes"]:
            hp = [(LOGO_X + x, LOGO_BASE + y) for x, y in hole[:-1]]
            letter = letter.cut(cq.Workplane("XY").workplane(offset=z0 - 0.1).polyline(hp).close()
                                .extrude(LOGO_H + 0.3))
        parts.append(letter)
    return parts


def logo_braille_cells():
    n = len(LOGO_BRAILLE)
    return [(LOGO_X + (i - (n - 1) / 2) * BRAILLE_CELL, ch) for i, ch in enumerate(LOGO_BRAILLE)]


def ring_rect(cx, cy, w, h, width, z0, z1, r_out=2.0):
    outer = rbox(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, z0, z1, r_out)
    inner = rbox(cx - w / 2 + width, cy - h / 2 + width, cx + w / 2 - width, cy + h / 2 - width,
                 z0 - 0.1, z1 + 0.1, max(r_out - width, 0.3))
    return outer.cut(inner)


# ============================================================ keys and caps
def make_key(ch):
    """Learning key. Prints top up (flange on the bed), no supports."""
    k = flange_prism(0, 0, KEY_BOTTOM, FLANGE_TOP)
    body = soft_top(key_prism(0, 0, FLANGE_TOP - 0.01, KEY_TOP), 0.35)
    k = k.union(body).cut(cyl(0, 0, TACT_ACT_D + 0.4, KEY_BOTTOM - 0.01, KEY_ACT))
    k = add_dots(k, 0, 0, KEY_TOP, PAT[ch])
    return k.translate((0, 0, -KEY_BOTTOM))


def make_practice_cap():
    """Big practice dot. Its ceiling rests on the latching switch's stem: latched = flush,
    released = LATCH_DROP proud. Prints top up (short bridge over the pocket)."""
    bottom = FLANGE_TOP - CAP_FL
    stem_up = PCB_TOP + LATCH_H            # 11.8
    top_up = CASE_TOP + LATCH_DROP         # 13.5
    cap = cyl(0, 0, CAP_D + 2.5, bottom, FLANGE_TOP)
    cap = cap.union(soft_top(cyl(0, 0, CAP_D, FLANGE_TOP - 0.01, top_up), 1.0))
    cap = cap.cut(cyl(0, 0, LATCH_BODY * SQ2 + 0.6, bottom - 0.01, stem_up))
    return cap.translate((0, 0, -bottom))


def make_check_cap():
    """CHECK: large dished cap on a 6x6 tact switch, 1.5 mm proud. Prints top up."""
    top = CASE_TOP + 1.5
    c = cyl(0, 0, CHECK_D + 2.5, KEY_BOTTOM, FLANGE_TOP)
    c = c.union(soft_top(cyl(0, 0, CHECK_D, FLANGE_TOP - 0.01, top), 1.2))
    c = c.cut(cq.Workplane("XY").sphere(40.0).translate((0, 0, top + 40.0 - 0.8)))
    c = c.cut(cyl(0, 0, TACT_ACT_D + 0.4, KEY_BOTTOM - 0.01, KEY_ACT))
    ring = (cq.Workplane("XY").workplane(offset=top - 0.9).circle(CHECK_D / 2 - 1.6)
            .circle(CHECK_D / 2 - 2.6).extrude(0.9))
    return c.union(ring).translate((0, 0, -KEY_BOTTOM))


def make_volume_cap(kind):
    """Volume button in the right edge: raised bar = quieter, raised cross = louder.
    Drawn in print orientation: flange on the bed, button face up (in the board, up = +x)."""
    c = rbox(-SC_H / 2, -SC_L / 2 - SC_FLY, SC_H / 2, SC_L / 2 + SC_FLY, 0, SC_FL, 0.6)
    top = SC_FL + WALL + SC_PROUD
    body = rbox(-SC_H / 2, -SC_L / 2, SC_H / 2, SC_L / 2, SC_FL - 0.01, top)
    body = soft_top(body.edges("|Z").fillet(1.2), 0.5)
    c = c.union(body)
    bars = [rbox(-0.5, -2.2, 0.5, 2.2, top - 0.01, top + 0.5)]
    if kind == "louder":
        bars.append(rbox(-1.5, -0.5, 1.5, 0.5, top - 0.01, top + 0.5))
    for b in bars:
        c = c.union(b)
    return c


def volume_cap_placed(kind, y):
    """The volume cap in the board: print +z turns to +x (outwards through the right wall)."""
    return make_volume_cap(kind).rotate((0, 0, 0), (0, 1, 0), 90).translate((SC_X0, y, SIDE_Z))


def make_slider_cap():
    """Captive slider cap (flange under the sheet). Prints flange down."""
    top = CASE_TOP + SL_UP
    c = rbox(-SL_L / 2, -SL_W / 2 - SL_FLANGE, SL_L / 2, SL_W / 2 + SL_FLANGE,
             SL_BOTTOM, FLANGE_TOP, 0.8)
    c = c.union(soft_top(rbox(-SL_L / 2, -SL_W / 2, SL_L / 2, SL_W / 2, FLANGE_TOP - 0.01,
                              top, 1.2), 0.7))
    for dx in (-2.0, 0.0, 2.0):
        c = c.cut(rbox(dx - 0.35, -SL_W / 2 - 0.1, dx + 0.35, SL_W / 2 + 0.1, top - 0.35,
                       top + 0.1))
    lx, ly, lz = SLIDE_LEVER
    lever_top = PCB_TOP + 3.5 + lz
    c = c.cut(rbox(-(lx + 0.2) / 2, -(ly + 0.3) / 2, (lx + 0.2) / 2, (ly + 0.3) / 2,
                   SL_BOTTOM - 0.01, lever_top + 0.6))
    return c.translate((0, 0, -SL_BOTTOM))


def make_splice():
    s = rbox(0, 0, 30.0, 12.0, 0, 4.0, 2.0)
    for x in (6.0, 24.0):
        s = s.cut(cyl(x, 6.0, SCREW_PILOT, -0.01, 3.6))
    return s


# ============================================================ top sheet
def make_sheet():
    """Flat 3 mm top sheet, printed FACE UP. Holes for every control; blind pilot holes
    from below; all touch marks are raised on top (number signs, ridge, rings, bars)."""
    s = board_outline(SHEET_UNDER, CASE_TOP, WALL + SHEET_GAP)
    holes = []
    for _, x, y in letter_keys() + digit_keys():
        holes.append(key_prism(x, y, SHEET_UNDER - 0.01, CASE_TOP + 0.01, grow=HOLE_CLEAR))
    for _, x, y in practice_dots():
        holes.append(cyl(x, y, CAP_D + 0.4, SHEET_UNDER - 0.01, CASE_TOP + 0.01))
    holes.append(cyl(*CHECK_C, CHECK_D + 0.4, SHEET_UNDER - 0.01, CASE_TOP + 0.01))
    for _, sx, n in SLIDERS:
        L = slider_slot_len(n)
        holes.append(rbox(sx - L / 2 - 0.15, SLIDER_Y - SL_W / 2 - 0.15, sx + L / 2 + 0.15,
                          SLIDER_Y + SL_W / 2 + 0.15, SHEET_UNDER - 0.01, CASE_TOP + 0.01, 1.0))
    gx, gy = SPK_C
    for i in range(-5, 6):
        for j in range(-5, 6):
            x, y = gx + 2.6 * i + (1.3 if j % 2 else 0.0), gy + 2.25 * j
            if (x - gx) ** 2 + (y - gy) ** 2 <= SPK_GRILLE_R ** 2:
                holes.append(cyl(x, y, 1.5, SHEET_UNDER - 0.01, CASE_TOP + 0.01))
    for x, y, _ in SCREWS:
        holes.append(cyl(x, y, SCREW_PILOT, SHEET_UNDER - 0.01, PILOT_TOP))
    s = cut_all(s, holes)

    z = CASE_TOP - 0.01
    marks = []
    # ridge between letters and digits
    marks.append(soft_top(rbox(8.0, RIDGE_Y - 0.6, BOARD_W - 8.0, RIDGE_Y + 0.6, z,
                               CASE_TOP + MARK_H), 0.35))
    # practice cell border, with the same cut corner as the keys and the board (dot 1)
    cx, cy = PRAC_C
    fw, fh = PRAC_PITCH + CAP_D + 7.0, 2 * PRAC_PITCH + CAP_D + 7.0
    marks.append(ring_cut(cx, cy, fw, fh, 1.0, z, CASE_TOP + MARK_H, 3.5, PRAC_CUT))
    # sliders: power ring + position bars (bars, so they aren't read as Braille dots)
    def bars(x, y, n):
        for j in range(n):
            bx = x + (j - (n - 1) / 2) * 1.6
            marks.append(rbox(bx - 0.4, y - 1.25, bx + 0.4, y + 1.25, z, CASE_TOP + 0.5))
    for name, sx, n in SLIDERS:
        L = slider_slot_len(n)
        left, right = sx - L / 2 - 2.2, sx + L / 2 + 2.2
        if name == "power":
            bars(right, SLIDER_Y, 1)
            marks.append(ring_rect(sx, SLIDER_Y, L + 13.0, SL_W + 8.0, 1.0, z,
                                   CASE_TOP + MARK_H, 2.5))
        elif n == 2:
            bars(left - 0.5, SLIDER_Y, 1)
            bars(right + 0.3, SLIDER_Y, 2)
        else:
            bars(left - 0.5, SLIDER_Y, 1)
            bars(sx, SLIDER_Y - SL_W / 2 - 2.7, 2)
            bars(right + 1.1, SLIDER_Y, 3)
    s = fuse_all(s, marks + logo_wordmark())
    # number signs: plain dots on the surface, like the dots on a key
    for sx, sy in sign_centres():
        s = add_dots(s, sx, sy, CASE_TOP, NUM_SIGN)
    for cx, ch in logo_braille_cells():          # "sparsh" in Braille under the wordmark
        s = add_dots(s, cx, LOGO_BRAILLE_Y, CASE_TOP, PAT[ch])
    return s


# ============================================================ frame
def make_frame():
    """Everything under the sheet: web, blocks resting on the boards, battery slab,
    speaker clamp, charger hold-downs, screw towers. Printed UPSIDE DOWN (web on the bed)."""
    f = board_outline(WEB_UNDER, SHEET_UNDER, WALL + LEDGE_W + 0.3)
    adds = [rbox(x0 + 0.5, y0 + 0.5, x1 - 0.5, y1 - 0.5, PCB_TOP, WEB_UNDER + 0.01, 1.0)
            for (x0, y0, x1, y1) in PCBS]
    bx, by, bw, bh, ears = bay_geometry()
    adds.append(rbox(bx, by, bx + bw, by + bh, BAY_TOP, WEB_UNDER + 0.01, 2.0))   # slab
    for (x, y) in ears:
        adds.append(cyl(x, y, TOWER_D, BAY_TOP, WEB_UNDER + 0.01))
    for x, y, kind in SCREWS:
        if kind == "post":
            adds.append(cyl(x, y, TOWER_D, PCB_TOP, WEB_UNDER + 0.01))
    jl, jw, jh = JACK_BODY                         # tab behind the headphone jack: takes the
    jx0 = BOARD_W - JACK_COLLAR[1] - jl            # plug's push; slot at the bottom for wires
    tab = rbox(jx0 - 2.4, JACK_Y - jw / 2 - 1.7, jx0 - 0.4, JACK_Y + jw / 2 + 1.7,
               FLOOR + 0.2, WEB_UNDER + 0.01)               # 0.4 mm gap: drops in on closing
    adds.append(tab.cut(rbox(jx0 - 2.5, JACK_Y - 3.0, jx0 - 0.3, JACK_Y + 3.0, FLOOR + 0.1,
                             FLOOR + 2.4)))
    cl, cw, ct, uh = CHG
    x_back = BOARD_W - WALL - cl
    for y in (CHG_Y - cw / 2 + 0.7, CHG_Y + cw / 2 - 0.7):      # charger hold-downs
        adds.append(cyl(x_back + 2.0, y, 1.6, FLOOR + ct + 0.1, WEB_UNDER + 0.01))
    f = fuse_all(f, adds)

    cuts = []
    z0, z1 = PCB_TOP - 0.01, SHEET_UNDER + 0.01
    for _, x, y in letter_keys() + digit_keys():
        cuts.append(flange_prism(x, y, z0, z1, extra=GUIDE_CLEAR))
    for _, x, y in practice_dots():
        cuts.append(cyl(x, y, CAP_D + 2.5 + 0.6, z0, z1))
    cuts.append(cyl(*CHECK_C, CHECK_D + 2.5 + 0.6, z0, z1))
    sd, sw, sh = SIDE_SW
    for _, y in SIDE_VOL:                          # right-angle volume switches
        cuts.append(rbox(SIDE_SW_FRONT - sd - 0.5, y - sw / 2 - 0.5, BOARD_W - WALL - 0.5,
                         y + sw / 2 + 0.5, z0, z1))
    jx1 = BOARD_W - JACK_COLLAR[1]                 # headphone jack: shallow pocket in the web
    jack_top = FLOOR + JACK_PCB_T + jh
    cuts.append(rbox(jx1 - jl - 0.15, JACK_Y - jw / 2 - 0.8, BOARD_W - WALL - 0.5,
                     JACK_Y + jw / 2 + 0.8, WEB_UNDER - 0.3, jack_top + 0.2))   # holds it down
    for (a, b, c, d) in PARTS_ZONES:               # room for small parts on the boards
        cuts.append(rbox(a, b, c, d, z0, WEB_UNDER - 0.5, 1.0))
    for _, sx, n in SLIDERS:
        hx = max(slider_slot_len(n) / 2 + 0.4, SLIDE_FRAME[n][0] / 2 + 0.5)
        cuts.append(rbox(sx - hx, SLIDER_Y - SL_W / 2 - SL_FLANGE - 0.4,
                         sx + hx, SLIDER_Y + SL_W / 2 + SL_FLANGE + 0.4, z0, z1, 0.8))
    for (a, b, c, d, h), extra in ((PICO, PICO_USB_ROOM), (DFP, 0.0)):
        top = PCB_TOP + h + 0.5
        cuts.append(rbox(a - 0.5, b - 0.5, c + 0.5 + extra, d + 0.5, z0,
                         z1 if top > WEB_UNDER - 0.3 else top, 0.0))
    gx, gy = SPK_C
    cuts.append(cyl(gx, gy, SPK_D - 4.0, WEB_UNDER - 0.01, z1))      # sound opening
    for x, y, _ in SCREWS:
        cuts.append(cyl(x, y, SCREW_CLEAR, z0 - 6.0, z1))
    return cut_all(f, cuts)


# ============================================================ shell
def make_shell(split=None):
    """Bottom case: floor, walls, sheet ledge, posts, battery bay, speaker cup,
    charger cradle with the USB-C opening in the right wall, rubber-foot recesses."""
    s = board_outline(0, CASE_TOP, 0.0).cut(board_outline(FLOOR, CASE_TOP + 1, WALL))
    s = soft_top(s, 0.8)
    # ledge under the sheet edge, with a stepped 45-degree underside (no supports)
    adds, cuts = [], []
    steps = 6
    for k in range(steps):
        w = LEDGE_W * (k + 1) / steps
        z_top = SHEET_UNDER - LEDGE_W * (steps - 1 - k) / steps
        adds.append(board_outline(z_top - LEDGE_W / steps - 0.01, z_top, WALL - 0.01)
                    .cut(board_outline(z_top - 1.0, z_top + 0.1, WALL + w)))
    for x, y, kind in SCREWS:
        top = {"pcb": PCB_BOT, "post": PCB_TOP, "ear": BAY_TOP}[kind]
        adds.append(cyl(x, y, 6.5 if kind == "pcb" else 6.0, FLOOR - 0.01, top))
        cuts.append(cyl(x, y, SCREW_CLEAR, -0.01, top + 0.01))
        cuts.append(cyl(x, y, SCREW_HEAD, -0.01, HEAD_SEAT))
    for x, y in PCB_POSTS:
        adds.append(cyl(x, y, 4.5, FLOOR - 0.01, PCB_BOT))
    bx, by, bw, bh, ears = bay_geometry()
    xi = BOARD_W - WALL
    adds.append(rbox(bx, by, bx + bw, by + bh, FLOOR - 0.01, BAY_TOP, 2.0)
                .cut(rbox(bx + 1.2, by + 1.2, bx + bw - 1.2, by + bh - 1.2, FLOOR, BAY_TOP + 1)))
    gx, gy = SPK_C
    cup_top = SPK_TOP - SPK_T
    adds.append(cyl(gx, gy, SPK_D + 1.0, FLOOR - 0.01, cup_top)
                .cut(cyl(gx, gy, SPK_D - 3.0, FLOOR, cup_top + 0.1)))
    cl, cw, ct, uh = CHG
    xb = xi - cl - 0.3
    adds.append(rbox(xb - 1.2, CHG_Y - cw / 2 - 1.5, xi + 0.01, CHG_Y + cw / 2 + 1.5,
                     FLOOR - 0.01, FLOOR + 2.0, 0.5)
                .cut(rbox(xb, CHG_Y - cw / 2 - 0.3, xi + 0.1, CHG_Y + cw / 2 + 0.3, FLOOR,
                          FLOOR + 2.1)))
    # headphone jack on its small board: side rails and a boss inside the wall. The stop behind
    # it is on the frame, so the jack can first slide forward into the collar hole
    jl, jw, jh = JACK_BODY
    jcd, jcl = JACK_COLLAR
    jx1 = BOARD_W - jcl                          # body front face; the collar ends flush outside
    jx0 = jx1 - jl
    jz0 = FLOOR + JACK_PCB_T                     # jack body bottom (on its board)
    for sgn in (-1, 1):
        yw = JACK_Y + sgn * (jw / 2 + 1.0 + 0.2 + 0.5)
        adds.append(rbox(jx0, yw - 0.5, xi + 0.01, yw + 0.5, FLOOR - 0.01, jz0 + 3.0))
    adds.append(rbox(jx1 + 0.1, JACK_Y - jw / 2 + 0.2, xi + 0.01, JACK_Y + jw / 2 - 0.2,
                     jz0, jz0 + jh))                                  # boss in front of the body
    s = fuse_all(s, adds)
    cuts.append(rbox(jx0 + 1.2, JACK_Y - jw / 2 + 0.2, jx1 - 1.2, JACK_Y + jw / 2 - 0.2,
                     FLOOR - 1.0, FLOOR + 0.01))                      # room for trimmed pins
    cuts.append(cq.Workplane("YZ").workplane(offset=jx1 - 0.3).center(JACK_Y, jz0 + jh / 2)
                .circle(jcd / 2 + 0.2).extrude(BOARD_W - jx1 + 1.0))  # collar hole
    for _, y in SIDE_VOL:                        # volume buttons: holes, and the ledge notched
        cuts.append(rbox(xi - 0.1, y - SC_L / 2 - 0.2, BOARD_W + 0.5, y + SC_L / 2 + 0.2,
                         SIDE_Z - SC_H / 2 - 0.2, SIDE_Z + SC_H / 2 + 0.2).edges("|X").fillet(1.2))
        cuts.append(rbox(xi - LEDGE_W - 0.4, y - SC_L / 2 - SC_FLY - 0.6, xi + 0.01,
                         y + SC_L / 2 + SC_FLY + 0.6, SHEET_UNDER - LEDGE_W - 0.4,
                         SHEET_UNDER + 0.1))
    cuts.append(rbox(bx + bw - 1.3, by + bh / 2 - 3, bx + bw + 0.1, by + bh / 2 + 3, FLOOR + 0.4,
                     BAY_TOP + 0.1))                                  # battery wire exit
    zc = FLOOR + ct + uh / 2
    cuts.append(rbox(xi - 0.5, CHG_Y - 4.8, BOARD_W + 0.5, CHG_Y + 4.8, zc - uh / 2 - 0.3,
                     zc + uh / 2 + 0.3).edges("|X").fillet(1.3))      # USB-C
    cuts.append(rbox(BOARD_W - 1.4, CHG_Y - 6.3, BOARD_W + 0.5, CHG_Y + 6.3, zc - 3.2,
                     zc + 3.2).edges("|X").fillet(2.0))               # plug recess
    for x, y in ((18.0, 18.0), (BOARD_W - 18.0, 18.0), (28.0, BOARD_H - 18.0),
                 (BOARD_W - 30.0, BOARD_H - 12.0)):
        cuts.append(cyl(x, y, 10.2, -0.01, 0.6))
    if SPLIT if split is None else split:
        for y in SPLICE_Y:
            for x in (X_SHELL_SPLIT - 9.0, X_SHELL_SPLIT + 9.0):
                cuts.append(cyl(x, y, SCREW_CLEAR, -0.01, FLOOR + 0.02))
                cuts.append(cyl(x, y, SCREW_HEAD, -0.01, 0.9))
    return cut_all(s, cuts)


# ============================================== bought parts (placeholder blocks)
def bought_parts():
    """(category, solid). Separate categories for switch bodies and moving actuators."""
    out = [("pcb", rbox(x0, y0, x1, y1, PCB_BOT, PCB_TOP)) for (x0, y0, x1, y1) in PCBS]
    tacts = [(x, y) for _, x, y in letter_keys() + digit_keys()] + [CHECK_C]
    for x, y in tacts:
        out.append(("switch_body", rbox(x - 3, y - 3, x + 3, y + 3, PCB_TOP, PCB_TOP + TACT_BODY_H)))
        out.append(("actuator", cyl(x, y, TACT_ACT_D, PCB_TOP + TACT_BODY_H - 0.01, PCB_TOP + TACT_H)))
    for _, x, y in practice_dots():
        h = LATCH_BODY / 2
        out.append(("switch_body", rbox(x - h, y - h, x + h, y + h, PCB_TOP, PCB_TOP + LATCH_BODY_H)))
        sx, sy = LATCH_STEM
        out.append(("actuator", rbox(x - sx / 2, y - sy / 2, x + sx / 2, y + sy / 2,
                                     PCB_TOP + LATCH_BODY_H - 0.01, PCB_TOP + LATCH_H)))
    lx, ly, lz = SLIDE_LEVER
    for _, sx, n in SLIDERS:
        fx, fy, fz = SLIDE_FRAME[n]
        out.append(("switch_body", rbox(sx - fx / 2, SLIDER_Y - fy / 2, sx + fx / 2,
                                        SLIDER_Y + fy / 2, PCB_TOP, PCB_TOP + fz)))
        lev = sx - SLIDE_TRAVEL * (n - 1) / 2
        out.append(("actuator", rbox(lev - lx / 2, SLIDER_Y - ly / 2, lev + lx / 2,
                                     SLIDER_Y + ly / 2, PCB_TOP + fz - 0.01, PCB_TOP + fz + lz)))
    sd, sw, sh = SIDE_SW
    ad, aw, ah = SIDE_ACT
    for _, y in SIDE_VOL:                       # right-angle switches at the practice board's edge
        out.append(("switch_body", rbox(SIDE_SW_FRONT - sd, y - sw / 2, SIDE_SW_FRONT, y + sw / 2,
                                        PCB_TOP, PCB_TOP + sh)))
        out.append(("actuator", rbox(SIDE_SW_FRONT - 0.01, y - aw / 2, SIDE_SW_FRONT + ad,
                                     y + aw / 2, SIDE_Z - ah / 2, SIDE_Z + ah / 2)))
    jl, jw, jh = JACK_BODY
    jx1 = BOARD_W - JACK_COLLAR[1]
    jz0 = FLOOR + JACK_PCB_T
    out.append(("pcb", rbox(jx1 - jl, JACK_Y - jw / 2 - 1.0, jx1, JACK_Y + jw / 2 + 1.0,
                            FLOOR, jz0)))                           # the jack's small board
    jack = rbox(jx1 - jl, JACK_Y - jw / 2, jx1, JACK_Y + jw / 2, jz0, jz0 + jh)
    jack = jack.union(cq.Workplane("YZ").workplane(offset=jx1 - 0.01).center(JACK_Y, jz0 + jh / 2)
                      .circle(JACK_COLLAR[0] / 2).extrude(JACK_COLLAR[1] + 0.01))
    out.append(("module", jack))
    for (a, b, c, d, h) in (PICO, DFP):
        out.append(("module", rbox(a, b, c, d, PCB_TOP, PCB_TOP + h)))
    a, b, c, d, h = AMP
    out.append(("module", rbox(a, b, c, d, FLOOR + FOAM, FLOOR + FOAM + h)))
    cl, cw, ct, uh = CHG
    xi = BOARD_W - WALL
    chg = rbox(xi - cl, CHG_Y - cw / 2, xi, CHG_Y + cw / 2, FLOOR, FLOOR + ct)
    chg = chg.union(rbox(xi - 7.35, CHG_Y - 4.47, xi, CHG_Y + 4.47, FLOOR + ct - 0.01,
                         FLOOR + ct + uh))
    out.append(("module", chg))
    bx, by = BAT_BAY
    ox = 1.2 + (BAY_IN[0] - BAT[0]) / 2
    oy = 1.2 + (BAY_IN[1] - BAT[1]) / 2
    out.append(("battery", rbox(bx + ox, by + oy, bx + ox + BAT[0], by + oy + BAT[1],
                                FLOOR + FOAM, FLOOR + FOAM + BAT[2], 1.0)))
    gx, gy = SPK_C
    out.append(("speaker", cyl(gx, gy, SPK_D, SPK_TOP - SPK_T, SPK_TOP)))
    return out


def moving_parts():
    """(category, name, solid at rest, list of (state, dx, dz) to test)."""
    out = []
    for ch, x, y in letter_keys():
        out.append(("key", f"key_{ch}", make_key(ch).translate((x, y, KEY_BOTTOM))))
    for d, x, y in digit_keys():
        ch = "abcdefghij"[DIGITS.index(d)]
        out.append(("key", f"digit_{d}", make_key(ch).translate((x, y, KEY_BOTTOM))))
    cb = FLANGE_TOP - CAP_FL
    for n, x, y in practice_dots():
        out.append(("cap", f"cap_{n}", make_practice_cap().translate((x, y, cb))))
    out.append(("check", "check", make_check_cap().translate((*CHECK_C, KEY_BOTTOM))))
    for kind, y in SIDE_VOL:
        out.append(("vol", f"vol_{kind}", volume_cap_placed(kind, y)))
    for name, sx, n in SLIDERS:
        x = sx - SLIDE_TRAVEL * (n - 1) / 2
        out.append(("slider", f"slider_{name}", make_slider_cap().translate((x, SLIDER_Y, SL_BOTTOM))))
    return out


def assembly(sheet, frame, shell):
    items = [("shell", "shell", shell), ("frame", "frame", frame), ("sheet", "sheet", sheet)]
    items += moving_parts()
    if SPLIT:
        for k, y in enumerate(SPLICE_Y):
            items.append(("splice", f"splice_{k}",
                          make_splice().translate((X_SHELL_SPLIT - 15.0, y - 6.0, FLOOR))))
    for i, (cat, solid) in enumerate(bought_parts()):
        items.append((cat, f"{cat}_{i}", solid))
    return items


def overlap(a, b):
    ba, bb = a.val().BoundingBox(), b.val().BoundingBox()
    if (ba.xmax < bb.xmin or bb.xmax < ba.xmin or ba.ymax < bb.ymin or bb.ymax < ba.ymin
            or ba.zmax < bb.zmin or bb.zmax < ba.zmin):
        return 0.0
    try:
        return sum(s.Volume() for s in a.intersect(b).solids().vals())
    except Exception:
        return -1.0


def clash_check(items, pairs):
    by = {}
    for cat, name, solid in items:
        by.setdefault(cat, []).append((name, solid))
    problems = []
    for a, b in pairs:
        for na, sa in by.get(a, []):
            for nb, sb in by.get(b, []):
                if na == nb:
                    continue
                v = overlap(sa, sb)
                if v > 0.01 or v < 0:
                    problems.append((na, nb, round(v, 3)))
    return problems


REST_PAIRS = [
    ("key", "sheet"), ("key", "frame"), ("key", "switch_body"), ("key", "shell"),
    ("cap", "sheet"), ("cap", "frame"), ("cap", "switch_body"), ("check", "sheet"),
    ("check", "frame"), ("check", "switch_body"), ("vol", "sheet"), ("vol", "frame"),
    ("vol", "switch_body"), ("vol", "shell"), ("vol", "actuator"), ("vol", "module"), ("slider", "sheet"), ("slider", "frame"), ("slider", "switch_body"),
    ("sheet", "frame"), ("sheet", "shell"), ("frame", "shell"), ("frame", "switch_body"),
    ("frame", "actuator"), ("frame", "pcb"), ("frame", "module"), ("frame", "battery"),
    ("frame", "speaker"), ("pcb", "shell"), ("switch_body", "shell"), ("module", "shell"),
    ("module", "pcb"), ("battery", "shell"), ("speaker", "shell"), ("splice", "shell"),
    ("splice", "pcb"), ("splice", "module"), ("splice", "frame"), ("sheet", "actuator"),
    ("sheet", "switch_body"), ("sheet", "module"), ("sheet", "speaker")]


def pressed_check(sheet, frame, shell):
    """Move every moving part through its travel and check it against fixed parts."""
    fixed = [("sheet", "sheet", sheet), ("frame", "frame", frame), ("shell", "shell", shell)]
    fixed += [(c, f"{c}_{i}", s) for i, (c, s) in enumerate(bought_parts())
              if c in ("pcb", "switch_body", "module")]
    moved = []
    for cat, name, solid in moving_parts():
        if cat in ("key", "check"):
            moved.append((cat, name + "@pressed", solid.translate((0, 0, -TACT_TRAVEL))))
        elif cat == "vol":                  # pressed sideways, into the board
            moved.append((cat, name + "@pressed",
                          solid.translate((-(SIDE_GAP + SIDE_TRAVEL), 0, 0))))
        elif cat == "cap":
            moved.append((cat, name + "@latched", solid.translate((0, 0, -LATCH_DROP))))
            moved.append((cat, name + "@full", solid.translate((0, 0, -LATCH_STROKE))))
        elif cat == "slider":
            n = {f"slider_{nm}": k for nm, _, k in SLIDERS}[name]
            for p in range(1, n):
                moved.append((cat, f"{name}@pos{p + 1}", solid.translate((SLIDE_TRAVEL * p, 0, 0))))
    pairs = [(c, f) for c in ("key", "check", "vol", "cap", "slider")
             for f in ("sheet", "frame", "shell", "pcb", "switch_body", "module")]
    return clash_check(moved + fixed, pairs)


def section_polys(items, axis, value, window):
    big = 1000.0
    lo, hi = window
    slab = (rbox(lo, value - 0.005, hi, value + 0.005, -big, big) if axis == "y" else
            rbox(value - 0.005, lo, value + 0.005, hi, -big, big))
    out = []
    for cat, name, solid in items:
        bb = solid.val().BoundingBox()
        if (axis == "y" and not bb.ymin <= value <= bb.ymax) or \
           (axis == "x" and not bb.xmin <= value <= bb.xmax):
            continue
        try:
            faces = solid.intersect(slab).faces(">Y" if axis == "y" else ">X").vals()
        except Exception:
            continue
        for f in faces:
            outer = f.outerWire()
            for w, hole in [(outer, False)] + [(iw, True) for iw in f.innerWires()]:
                segs = []
                for e in w.Edges():
                    n = 2 if e.geomType() == "LINE" else 12
                    segs.append([(p.x if axis == "y" else p.y, p.z)
                                 for p in e.positions([i / n for i in range(n + 1)])])
                pts = list(segs.pop(0))
                while segs:
                    end = pts[-1]
                    best, rev, dbest = 0, False, 1e9
                    for k, sg in enumerate(segs):
                        for r, q in ((False, sg[0]), (True, sg[-1])):
                            d = (q[0] - end[0]) ** 2 + (q[1] - end[1]) ** 2
                            if d < dbest:
                                best, rev, dbest = k, r, d
                    sg = segs.pop(best)
                    pts += list(reversed(sg)) if rev else sg
                out.append(dict(cat=cat, name=name, hole=hole,
                                pts=[(round(a, 3), round(b, 3)) for a, b in pts]))
    return out


# ============================================================ export
def split_x(solid, x):
    big = 1000.0
    return (solid.intersect(rbox(-big, -big, x, big, -big, big)),
            solid.intersect(rbox(x, -big, big, big, -big, big)))


def volume_cm3(wp):
    return sum(s.Volume() for s in wp.solids().vals()) / 1000.0


def export(name, wp, info, qty, note, dirs):
    step_dir, stl_dir = dirs
    cq.exporters.export(wp, os.path.join(step_dir, name + ".step"))
    cq.exporters.export(wp, os.path.join(stl_dir, name + ".stl"), tolerance=0.02,
                        angularTolerance=0.15)
    v = volume_cm3(wp)
    bb = wp.val().BoundingBox()
    info[name] = dict(qty=qty, volume_cm3=round(v, 2), grams_petg=round(v * 1.27, 1),
                      size_mm=[round(bb.xlen, 1), round(bb.ylen, 1), round(bb.zlen, 1)],
                      note=note)
    print(f"{name:<22} x{qty:<3} {v:7.2f} cm3  {bb.xlen:6.1f} x {bb.ylen:6.1f} x {bb.zlen:5.1f}")


def main():
    small_only = "--small" in sys.argv
    step_dir, stl_dir, ref_dir = (os.path.join(OUT, d) for d in ("step", "stl", "ref"))
    for d in (step_dir, stl_dir, ref_dir):
        os.makedirs(d, exist_ok=True)
    dirs = (step_dir, stl_dir)
    info = {}
    for ch in PAT:
        qty = 2 if ch in "abcdefghij" else 1
        note = (f"top up; also digit {DIGITS['abcdefghij'.index(ch)]}" if qty == 2 else "top up")
        export(f"key_{ch}", make_key(ch), info, qty, note, dirs)
    export("practice_cap", make_practice_cap(), info, 6, "top up", dirs)
    export("check_cap", make_check_cap(), info, 1, "top up", dirs)
    export("volume_cap_quieter", make_volume_cap("quieter"), info, 1, "flange down", dirs)
    export("volume_cap_louder", make_volume_cap("louder"), info, 1, "flange down", dirs)
    export("slider_cap", make_slider_cap(), info, 3, "flange down", dirs)
    if SPLIT:
        export("splice_bar", make_splice(), info, 2, "flat", dirs)
    if not small_only:
        sheet, frame, shell = make_sheet(), make_frame(), make_shell()

        def sheet_print(wp):      # face up: just drop it onto the bed
            return wp.translate((0, 0, -SHEET_UNDER))

        def frame_print(wp):      # upside down: web on the bed
            return wp.rotate((0, 0, 0), (1, 0, 0), 180).translate((0, 0, SHEET_UNDER))

        if SPLIT:
            for nm, part in (("left", 0), ("right", 1)):
                export(f"top_sheet_{nm}", sheet_print(split_x(sheet, X_TOP_SPLIT)[part]), info,
                       1, "FACE UP (as exported)", dirs)
                export(f"frame_{nm}", frame_print(split_x(frame, X_TOP_SPLIT)[part]), info, 1,
                       "UPSIDE DOWN (as exported)", dirs)
                export(f"shell_{nm}", split_x(shell, X_SHELL_SPLIT)[part], info, 1,
                       "floor down", dirs)
        else:
            export("top_sheet", sheet_print(sheet), info, 1, "FACE UP (as exported)", dirs)
            export("frame", frame_print(frame), info, 1, "UPSIDE DOWN (as exported)", dirs)
            export("shell", shell, info, 1, "floor down", dirs)
        if SPLIT:                 # also a one-piece set, for beds of 280 x 165 mm or more
            od = os.path.join(OUT, "onepiece")
            dirs1 = (os.path.join(od, "step"), os.path.join(od, "stl"))
            for d in dirs1:
                os.makedirs(d, exist_ok=True)
            info1 = {}
            export("top_sheet", sheet_print(sheet), info1, 1, "FACE UP (as exported)", dirs1)
            export("frame", frame_print(frame), info1, 1, "UPSIDE DOWN (as exported)", dirs1)
            export("shell", make_shell(split=False), info1, 1, "floor down", dirs1)
            with open(os.path.join(od, "parts.json"), "w") as f:
                json.dump(info1, f, indent=1)

        items = assembly(sheet, frame, shell)
        asm = cq.Assembly()
        for cat, name, solid in items:
            asm.add(solid, name=name)
        asm.export(os.path.join(step_dir, "ASSEMBLY_sparsh.step"))
        rest = clash_check(items, REST_PAIRS)
        pressed = pressed_check(sheet, frame, shell)
        with open(os.path.join(OUT, "clash_report.json"), "w") as f:
            json.dump(dict(at_rest=rest, moving=pressed), f, indent=1)
        print(f"clash check at rest: {len(rest)} overlaps; moving parts: {len(pressed)}")
        for p in (rest + pressed)[:40]:
            print("  ", p)
        secs = {
            "digit_row_y15": section_polys(items, "y", DIG_Y, (0, 75)),
            "letters_row_y98": section_polys(items, "y", 98.0, (0, 70)),
            "column_x33": section_polys(items, "x", 33.0, (0, BOARD_H)),
            "practice_x213": section_polys(items, "x", 213.0, (0, BOARD_H)),
            "jack_y34": section_polys(items, "y", JACK_Y, (225.0, BOARD_W + 1)),
            "volume_y100": section_polys(items, "y", SIDE_VOL[1][1], (225.0, BOARD_W + 1)),
        }
        with open(os.path.join(OUT, "sections.json"), "w") as f:
            json.dump(secs, f)

        by_cat = {}
        for cat, solid in bought_parts():
            by_cat.setdefault(cat, []).append(solid.val())
        inst = []
        for cat, solids in by_cat.items():
            cq.exporters.export(cq.Workplane("XY").newObject([cq.Compound.makeCompound(solids)]),
                                os.path.join(ref_dir, f"{cat}.stl"), tolerance=0.05,
                                angularTolerance=0.3)
            inst.append(dict(stl=f"ref/{cat}", t=[0, 0, 0], cat=cat))
        for ch, x, y in letter_keys():
            inst.append(dict(stl=f"key_{ch}", t=[x, y, KEY_BOTTOM], cat="key"))
        for d, x, y in digit_keys():
            inst.append(dict(stl=f"key_{'abcdefghij'[DIGITS.index(d)]}", t=[x, y, KEY_BOTTOM],
                             cat="key"))
        for n, x, y in practice_dots():
            inst.append(dict(stl="practice_cap", t=[x, y, FLANGE_TOP - CAP_FL], cat="cap"))
        inst.append(dict(stl="check_cap", t=[*CHECK_C, KEY_BOTTOM], cat="check"))
        for kind, y in SIDE_VOL:
            inst.append(dict(stl=f"volume_cap_{kind}", t=[SC_X0, y, SIDE_Z], cat="vol",
                             rot="y90"))
        for name, sx, n in SLIDERS:
            inst.append(dict(stl="slider_cap", t=[sx - SLIDE_TRAVEL * (n - 1) / 2, SLIDER_Y,
                                                  SL_BOTTOM], cat="slider"))
        halves = ["left", "right"] if SPLIT else [None]
        for h in halves:
            sfx = f"_{h}" if h else ""
            inst.append(dict(stl=f"top_sheet{sfx}", t=[0, 0, SHEET_UNDER], cat="sheet"))
            inst.append(dict(stl=f"frame{sfx}", t=[0, 0, 0], cat="frame", flip_z=SHEET_UNDER))
        for h in (["left", "right"] if SPLIT else [None]):
            inst.append(dict(stl=f"shell{'_' + h if h else ''}", t=[0, 0, 0], cat="shell"))
        if SPLIT:
            for y in SPLICE_Y:
                inst.append(dict(stl="splice_bar", t=[X_SHELL_SPLIT - 15.0, y - 6.0, FLOOR],
                                 cat="splice"))
        layout = dict(
            instances=inst, board=[BOARD_W, BOARD_H, CASE_TOP],
            signs=[[sx, sy, 4.6, 7.8] for sx, sy in sign_centres()],
            controls=dict(sliders=[[n, x, SLIDER_Y, k, slider_slot_len(k)] for n, x, k in SLIDERS],
                          volume=[[k, BOARD_W, y, SIDE_Z] for k, y in SIDE_VOL],
                          jack=[BOARD_W, JACK_Y, FLOOR + JACK_PCB_T + JACK_BODY[2] / 2],
                          logo=[LOGO_X, LOGO_BASE, LOGO_BRAILLE_Y], amp=list(AMP),
                          check=list(CHECK_C),
                          practice=list(PRAC_C), usb=[BOARD_W, CHG_Y, FLOOR + CHG[2] + CHG[3] / 2],
                          speaker=list(SPK_C), battery=list(BAT_BAY), pico=list(PICO),
                          dfp=list(DFP), charger=[BOARD_W - WALL - CHG[0] / 2, CHG_Y]))
        with open(os.path.join(OUT, "assembly.json"), "w") as f:
            json.dump(layout, f, indent=1)
    with open(os.path.join(OUT, "parts.json"), "w") as f:
        json.dump(info, f, indent=1)
    if not small_only:
        for d, ext in ((stl_dir, ".stl"), (step_dir, ".step")):
            for fn in os.listdir(d):
                if fn.endswith(ext) and fn[:-len(ext)] not in info and not fn.startswith("ASSEMBLY"):
                    os.remove(os.path.join(d, fn))
                    print("removed stale", fn)
    total = sum(v["grams_petg"] * v["qty"] for v in info.values())
    print(f"total PETG (solid volume, before infill savings): {total:.0f} g")


if __name__ == "__main__":
    main()
