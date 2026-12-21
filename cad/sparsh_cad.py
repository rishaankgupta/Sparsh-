#!/usr/bin/env python3
"""
Sparsh: parametric CAD for every 3D-printed part (CadQuery 2.8).

Run:   python sparsh_cad.py            -> out/step/*.step, out/stl/*.stl, out/parts.json
       python sparsh_cad.py --small    -> only the small parts (fast check)

Coordinates: origin at the board's front-left bottom corner. x to the right,
y away from the child, z up. Units: mm. All values marked ASSUMED come from
parts we have not measured yet. Change them here, re-run, and re-print.
"""
import json
import math
import os
import sys

import cadquery as cq

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
SQ2 = math.sqrt(2.0)

# =============================================================== parameters
# --- board
BOARD_W, BOARD_H = 277.0, 161.0     # footprint (8 mm padding round the parts)
CASE_TOP = 12.5                     # top surface height = case thickness
WALL = 2.0                          # side wall thickness
FLOOR = 1.6                         # floor thickness
CORNER_R = 6.0                      # outside corner radius (plan view)
BOARD_CUT = 12.0                    # cut corner at the board's top-left (orientation cue)
PLATE_T = 2.0                       # top plate skin
PLATE_GAP = 0.2                     # plate edge to wall gap
PLATE_UNDER = CASE_TOP - PLATE_T    # 10.5, underside of the top skin
FLANGE_GAP = 0.2                    # key / cap flange to plate underside at rest

# --- printing: set SPLIT = False if your bed is at least 280 x 165 mm
SPLIT = True
X_PLATE_SPLIT = 156.4               # through gaps in the letter and digit rows
X_SHELL_SPLIT = 140.0               # offset from the plate split, so the plate bridges it
SPLICE_Y = (34.5, 140.0)            # splice bars across the shell seam (free floor space)

# --- electronics heights (ASSUMED until the PCBs exist)
PCB_T = 1.6
MAIN_PCB_TOP = 5.4                  # letters + digits PCBs (on 2.2 mm floor posts)
PRAC_PCB_TOP = FLOOR + PCB_T        # practice + CHECK PCB sits on the floor: 3.2
TACT_H = 4.3                        # 6x6 tactile switch, body + actuator (Same Sky TS06 range)
TACT_ACT_D = 3.5                    # actuator diameter (ASSUMED, typical)
LATCH_H = 9.5                       # 5.8 mm self-locking switch, body + stem, no pins (listing)
LATCH_BODY = 5.8                    # body width
LATCH_BODY_H = 6.2                  # body height (ASSUMED)
LATCH_DROP = 1.5                    # stem drop when latched (ASSUMED: measure!)
LATCH_STEM = (2.4, 2.4)             # stem section (ASSUMED: measure!)
LATCH_STROKE = 3.0                  # full press travel, released to bottomed (ASSUMED)
CHECK_TACT_H = 7.3                  # tall 6x6 tactile switch for CHECK (TS04 range)

# --- layout (key centres)
KEY_W, KEY_H = 12.0, 14.0
KEY_R, KEY_CUT = 1.8, 2.5
LET_X0, LET_PITCH = 14.0, 19.0
LET_ROWS = [("abcdefghij", 98.0), ("klmnopqrst", 76.0), ("uvwxyz", 54.0)]
DIG_X0, DIG_PITCH, DIG_Y = 21.0, 25.0, 15.0
NS_DX = -9.8                        # number-sign cell centre, left of each digit key
                                    # (sign's dots 7.4 mm from its key, 12.8 mm from the
                                    #  previous key, so the sign still belongs to its own key)
RIDGE_Y = 38.0                      # groove between letters and digits
PRAC_C = (222.0, 74.0)              # practice cell centre
PRAC_PITCH, CAP_D = 18.0, 11.0
CHECK_C, CHECK_D = (259.0, 74.0), 20.0
SPK_C, SPK_GRILLE_R, SPK_D, SPK_T = (244.0, 138.0), 13.0, 30.0, 5.0   # speaker (ASSUMED)

# --- controls: three slide switches in the top row, on one small "controls PCB"
#     that also carries the microcontroller and the DFPlayer.
#     Slide switch = SS12D00 type: 2 mm travel per position (C&K SS12D07 datasheet),
#     frame 3.5 mm tall (SS series datasheet); body and lever size ASSUMED.
SLIDE_TRAVEL = 2.0                  # per position (datasheet)
SLIDE_FRAME = (8.6, 3.6, 3.5)       # body x, y, z (ASSUMED except the 3.5 mm height)
SLIDE_LEVER = (2.0, 1.5, 2.0)       # lever x, y, height above the frame: "G2" (2 mm)
SLIDERS = [("power", 100.0, 2), ("mode", 130.0, 2), ("set", 160.0, 3)]   # name, x, positions
SLIDER_Y = 120.0
SL_L, SL_W = 7.0, 5.0               # slider cap top, along x (travel) and y
SL_UP = 0.8                         # cap top above the board
SL_FLANGE = 1.2                     # flange overhang under the plate, each side in y
SL_FL_T = 1.0                       # flange thickness
SL_REST = 0.4                       # flange to switch frame: a hard press lands on the frame
SL_LEVER_IN = 1.5                   # how far the lever goes into the cap
SL_BOTTOM = PLATE_UNDER - FLANGE_GAP - SL_FL_T        # 9.3, cap bottom (print bed)
SLIDE_FRAME_TOP = SL_BOTTOM - SL_REST                 # 8.9
CTRL_PCB_TOP = SLIDE_FRAME_TOP - SLIDE_FRAME[2]       # 5.4, same as the main PCBs
SL_LEVER_TOP = SLIDE_FRAME_TOP + SLIDE_LEVER[2]       # 10.9
CTRL_PCB = (88.0, 109.0, 226.0, 130.0)                         # x0, y0, x1, y1
MCU_ZONE = (166.0, 110.5, 201.0, 129.0, 4.5)   # x0, y0, x1, y1, height (board not chosen)
DFP_ZONE = (204.0, 110.0, 224.0, 130.0, 4.0)   # DFPlayer Mini 20 x 20 mm (datasheet)

# --- edge parts
CHG = (28.0, 17.0, 1.0, 3.2)        # TP4056 USB-C charger: L, W, PCB t, USB-C height
USB_X = 108.5                       # charger centre and USB-C port, back wall
JACK = (14.1, 5.0, 6.0)             # PJ-320A 3.5 mm jack L x W x H (listings)
JACK_X, JACK_PED = 175.0, 1.5       # back wall; pedestal under the jack
VOL_C = (269.8, 118.0)              # dial-pot wheel centre: rim 0.8 mm out of the right side
VOL_WHEEL = (16.0, 2.5)             # wheel diameter, thickness (listings: 16 x 2-3 mm)
VOL_BODY = (13.0, 3.5)              # body width (square), height (ASSUMED: not published)
VOL_PED = 1.5                       # pedestal under the pot (wheel top stays under the ledge)
BAT = (65.0, 40.0, 5.0)             # LiPo pack incl. protection board, L x W x T
                                    # (ASSUMED: a "504060" cell is 60 mm + ~5 mm of PCM)
BAT_BAY = (9.8, 109.6)              # bay corner (outside of bay walls)
BAY_IN = (68.0, 44.0)               # bay inside size: pack + room for wires and foam
PCB_L = (5.5, 44.0, 202.5, 108.0)   # x0, y0, x1, y1
PCB_D = (9.0, 5.0, 254.0, 25.0)     # starts at x=9 to leave room for the corner tower
PCB_P = (204.0, 43.0, 271.0, 105.0)

# --- key piece
KEY_UP = 1.0                        # key top above the plate
KEY_TOP = CASE_TOP + KEY_UP         # 13.5
KEY_TOP_T = 1.6
FLANGE_W = 1.0                      # key flange overhang (stops pull-out)
SOCKET_D_KEY = 0.35                 # actuator recess depth
KEY_ACT = MAIN_PCB_TOP + TACT_H     # actuator top, 9.7
KEY_BOTTOM = KEY_ACT - SOCKET_D_KEY # 9.35, the key's print bed plane
GUIDE_CLEAR = 0.3                   # flange to rib clearance
HOLE_CLEAR = 0.2                    # key to plate hole clearance

# --- dots
DOT_A, DOT_H, DOT_S = 0.75, 0.7, 2.4
DOTS = "printed"                    # "printed" domes, or "balls" (1.5 mm balls in 0.8 mm holes)
BALL_HOLE_D, BALL_HOLE_DEPTH = 1.45, 0.8

# --- screws (M2 x 10 self-tapping, from below)
SCREW_PILOT, SCREW_CLEAR, SCREW_HEAD, SCREW_HEAD_H = 1.7, 2.3, 4.2, 1.2
TOWER_D = 5.0

PAT = {"a": "1", "b": "12", "c": "14", "d": "145", "e": "15", "f": "124", "g": "1245",
       "h": "125", "i": "24", "j": "245", "k": "13", "l": "123", "m": "134", "n": "1345",
       "o": "135", "p": "1234", "q": "12345", "r": "1235", "s": "234", "t": "2345",
       "u": "136", "v": "1236", "w": "2456", "x": "1346", "y": "13456", "z": "1356"}
NUM_SIGN = "3456"
DIGITS = "1234567890"


# ================================================================== layout
def letter_keys():
    out = []
    for chars, y in LET_ROWS:
        for i, ch in enumerate(chars):
            out.append((ch, LET_X0 + LET_PITCH * i, y))
    return out


def digit_keys():
    return [(d, DIG_X0 + DIG_PITCH * i, DIG_Y) for i, d in enumerate(DIGITS)]


def dot_xy(cx, cy, n, s=DOT_S):
    col, row = (0 if n <= 3 else 1), (n - 1) % 3
    return cx + (col - 0.5) * s, cy + (1 - row) * s


def practice_dots():
    return [(n, *dot_xy(*PRAC_C, n, PRAC_PITCH)) for n in range(1, 7)]


# Screw points: plate tower -> through a PCB (if any) -> floor boss. (x, y, pcb_top or None)
SCREWS = [
    (42.5, 87.0, MAIN_PCB_TOP), (99.5, 87.0, MAIN_PCB_TOP), (137.5, 87.0, MAIN_PCB_TOP),
    (42.5, 65.0, MAIN_PCB_TOP), (99.5, 65.0, MAIN_PCB_TOP), (175.5, 60.0, MAIN_PCB_TOP),
    # digit row: in the 6 mm gap between a key and the next number-sign tile
    (DIG_X0 + DIG_PITCH * 1 + 9.3, DIG_Y, MAIN_PCB_TOP),
    (DIG_X0 + DIG_PITCH * 4 + 9.3, DIG_Y, MAIN_PCB_TOP),
    (DIG_X0 + DIG_PITCH * 7 + 9.3, DIG_Y, MAIN_PCB_TOP),
    (208.0, 47.0, PRAC_PCB_TOP), (267.0, 47.0, PRAC_PCB_TOP), (208.0, 101.0, PRAC_PCB_TOP),
    (240.0, 101.0, PRAC_PCB_TOP),
    # controls PCB
    (91.0, 112.0, CTRL_PCB_TOP), (145.0, 112.0, CTRL_PCB_TOP), (145.0, 127.5, CTRL_PCB_TOP),
    # no PCB under these: plate tower down to a floor boss
    (150.0, 152.0, None), (205.0, 152.0, None), (266.0, 141.0, None),
    (6.0, 7.0, None), (270.0, 8.0, None), (95.0, 154.0, None),
]


# ============================================================ 2D helpers
def outline(wp, cx, cy, w, h, r, cut):
    """Closed key-style outline: 3 rounded corners, cut top-left corner."""
    x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2
    s = math.sin(math.pi / 4)
    return (wp.moveTo(x0 + cut, y1)
            .lineTo(x1 - r, y1)
            .threePointArc((x1 - r + r * s, y1 - r + r * s), (x1, y1 - r))
            .lineTo(x1, y0 + r)
            .threePointArc((x1 - r + r * s, y0 + r - r * s), (x1 - r, y0))
            .lineTo(x0 + r, y0)
            .threePointArc((x0 + r - r * s, y0 + r - r * s), (x0, y0 + r))
            .lineTo(x0, y1 - cut)
            .close())


def key_prism(cx, cy, z0, z1, grow=0.0, w=KEY_W, h=KEY_H, r=KEY_R, cut=KEY_CUT):
    """Key outline grown outward by `grow`, extruded from z0 to z1."""
    wp = cq.Workplane("XY").workplane(offset=z0)
    wp = outline(wp, cx, cy, w + 2 * grow, h + 2 * grow, max(r + grow, 0.3),
                 cut + grow * (2 - SQ2))
    return wp.extrude(z1 - z0)


def rbox(x0, y0, x1, y1, z0, z1, r=0.0):
    b = (cq.Workplane("XY").workplane(offset=z0)
         .center((x0 + x1) / 2, (y0 + y1) / 2).rect(x1 - x0, y1 - y0).extrude(z1 - z0))
    if r > 0:
        b = b.edges("|Z").fillet(r)
    return b


def cyl(x, y, d, z0, z1):
    return (cq.Workplane("XY").workplane(offset=z0).center(x, y)
            .circle(d / 2).extrude(z1 - z0))


def dome(x, y, z, a=DOT_A, h=DOT_H):
    """Spherical cap of base radius a and height h, base centred at (x, y, z)."""
    R = (a * a + h * h) / (2 * h)
    zc = h - R                                   # sphere centre relative to the base
    ang = math.atan2(a, -zc) / 2                 # half-way along the arc
    mid = (R * math.sin(ang), zc + R * math.cos(ang))
    prof = (cq.Workplane("XZ").moveTo(0, 0).lineTo(a, 0)
            .threePointArc(mid, (0, h)).close()
            .revolve(360, (0, 0, 0), (0, 1, 0)))
    return prof.translate((x, y, z))


def add_dots(solid, cx, cy, z, dots):
    for ch in str(dots):
        x, y = dot_xy(cx, cy, int(ch))
        if DOTS == "balls":
            solid = solid.cut(cyl(x, y, BALL_HOLE_D, z - BALL_HOLE_DEPTH, z + 0.01))
        else:
            solid = solid.union(dome(x, y, z - 0.01, h=DOT_H + 0.01))
    return solid


# ============================================================== small parts
def flange_prism(cx, cy, z0, z1, extra=0.0):
    """Key outline grown by FLANGE_W at the top and bottom edges only (not the sides),
    so a number-sign tile fits beside a digit key."""
    g = key_prism(cx, cy, z0, z1, grow=FLANGE_W + extra)
    lim = rbox(cx - KEY_W / 2 - extra, cy - 50, cx + KEY_W / 2 + extra, cy + 50, z0 - 1, z1 + 1)
    return g.intersect(lim)


def make_key(ch):
    """Learning key: solid stepped piece. Prints top-up, flat bottom, no supports."""
    pattern = PAT[ch]
    flange_top = PLATE_UNDER - FLANGE_GAP
    k = flange_prism(0, 0, KEY_BOTTOM, flange_top)
    body = key_prism(0, 0, flange_top - 0.01, KEY_TOP)
    body = body.faces(">Z").edges().fillet(0.35)
    k = k.union(body)
    k = k.cut(cyl(0, 0, TACT_ACT_D + 0.4, KEY_BOTTOM - 0.01, KEY_ACT))   # actuator socket
    k = add_dots(k, 0, 0, KEY_TOP, pattern)
    return k.translate((0, 0, -KEY_BOTTOM))     # on the print bed


# Number signs are printed as part of the bottom case: a pillar rises from the floor,
# through a cut-out in the digits PCB and a hole in the top plate, and carries the
# 4 domes on its top, flush with the board surface. No separate part, nothing moves.
SIGN_W, SIGN_H = 4.6, 8.4            # pillar section (the 4 dots span 3.9 x 6.3)
SIGN_CLEAR = 0.25                    # pillar to top-plate hole, each side
SIGN_PCB_CLEAR = 0.5                 # pillar to digits-PCB cut-out, each side


def sign_centres():
    return [(x + NS_DX, y) for _, x, y in digit_keys()]


def make_sign_pillar(cx, cy):
    """One number-sign pillar in board coordinates (it becomes part of the shell)."""
    base = rbox(cx - SIGN_W / 2 - 0.8, cy - SIGN_H / 2 - 0.8, cx + SIGN_W / 2 + 0.8,
                cy + SIGN_H / 2 + 0.8, FLOOR - 0.01, FLOOR + 0.8, 1.4)    # wider foot
    col = rbox(cx - SIGN_W / 2, cy - SIGN_H / 2, cx + SIGN_W / 2, cy + SIGN_H / 2,
               FLOOR + 0.7, CASE_TOP, 1.0)
    col = col.faces(">Z").edges().fillet(0.3)
    return add_dots(base.union(col), cx, cy, CASE_TOP, NUM_SIGN)


def make_practice_cap():
    """Jumbo practice dot. Flush when its switch is latched, up by LATCH_DROP when released."""
    stem_up = PRAC_PCB_TOP + LATCH_H                 # stem top when released
    top_up = CASE_TOP + LATCH_DROP                   # cap top when released
    flange_top = PLATE_UNDER - FLANGE_GAP
    bottom = flange_top - 1.0
    cap = cyl(0, 0, CAP_D + 2.5, bottom, flange_top)
    cap = cap.union(cyl(0, 0, CAP_D, flange_top - 0.01, top_up))
    cap = cap.faces(">Z").edges().fillet(1.0)
    # round pocket that clears the square switch body over the whole stroke,
    # then a shallow stem socket at its ceiling
    pocket_top = stem_up - 0.25
    body_top = PRAC_PCB_TOP + LATCH_BODY_H
    if pocket_top - LATCH_STROKE < body_top + 0.1:
        print("NOTE: with the ASSUMED switch sizes the cap pocket ceiling comes within "
              f"{pocket_top - LATCH_STROKE - body_top:.2f} mm of the switch body at full "
              "stroke. Re-check with the measured switch.")
    cap = cap.cut(cyl(0, 0, LATCH_BODY * SQ2 + 0.6, bottom - 0.01, pocket_top))
    cap = cap.cut(rbox(-LATCH_STEM[0] / 2 - 0.1, -LATCH_STEM[1] / 2 - 0.1,
                       LATCH_STEM[0] / 2 + 0.1, LATCH_STEM[1] / 2 + 0.1,
                       pocket_top - 0.01, stem_up, 0.2))
    return cap.translate((0, 0, -bottom))


def make_check_cap():
    """CHECK button: large dished cap, 1.5 mm proud of the plate."""
    act = PRAC_PCB_TOP + CHECK_TACT_H
    top = CASE_TOP + 1.5
    flange_top = PLATE_UNDER - FLANGE_GAP
    bottom = flange_top - 1.0
    c = cyl(0, 0, CHECK_D + 2.5, bottom, flange_top)
    c = c.union(cyl(0, 0, CHECK_D, flange_top - 0.01, top))
    c = c.faces(">Z").edges().fillet(1.2)
    dish = cq.Workplane("XY").sphere(40.0).translate((0, 0, top + 40.0 - 0.8))
    c = c.cut(dish)
    c = c.cut(cyl(0, 0, TACT_ACT_D + 0.4, bottom - 0.01, act))
    # a raised ring tells the finger "this is the button"
    ring = (cq.Workplane("XY").workplane(offset=top - 0.9).circle(CHECK_D / 2 - 1.6)
            .circle(CHECK_D / 2 - 2.6).extrude(0.9))
    c = c.union(ring)
    return c.translate((0, 0, -bottom))


def make_slider_cap():
    """Captive cap for a slide switch. Its flange sits under the top plate (like the keys),
    so a child can't pull it off. The switch lever fits in a socket underneath.
    A hard press lands the flange on the switch's steel frame, not on the lever.
    Prints flange-down, no supports."""
    top = CASE_TOP + SL_UP
    flange_top = SL_BOTTOM + SL_FL_T
    c = rbox(-SL_L / 2, -SL_W / 2 - SL_FLANGE, SL_L / 2, SL_W / 2 + SL_FLANGE,
             SL_BOTTOM, flange_top, 0.8)
    body = rbox(-SL_L / 2, -SL_W / 2, SL_L / 2, SL_W / 2, flange_top - 0.01, top, 1.2)
    body = body.faces(">Z").edges().fillet(0.7)
    c = c.union(body)
    for dx in (-2.0, 0.0, 2.0):                  # grip grooves across the top
        c = c.cut(rbox(dx - 0.35, -SL_W / 2 - 0.1, dx + 0.35, SL_W / 2 + 0.1,
                       top - 0.35, top + 0.1))
    lx, ly = SLIDE_LEVER[0] + 0.15, SLIDE_LEVER[1] + 0.3
    c = c.cut(rbox(-lx / 2, -ly / 2, lx / 2, ly / 2, SL_BOTTOM - 0.01,
                   SL_BOTTOM + SL_REST + SL_LEVER_IN + 0.8))   # socket, 0.8 mm spare at top
    return c.translate((0, 0, -SL_BOTTOM))


def slider_slot_len(n_pos):
    return SL_L + SLIDE_TRAVEL * (n_pos - 1)


def bay_geometry():
    """Battery bay outer box and the 4 cover-screw points (on ears outside the walls)."""
    bx, by = BAT_BAY
    bw, bh = BAY_IN[0] + 2.4, BAY_IN[1] + 2.4
    ears = [(bx - 3.6, by + 4.0), (bx - 3.6, by + bh - 4.0),
            (bx + bw + 3.6, by + 4.0), (bx + bw + 3.6, by + bh - 4.0)]
    return bx, by, bw, bh, ears


def make_battery_cover():
    """Rigid lid over the battery bay. Keeps keys, screws and PCBs off the cell."""
    bx, by, bw, bh, ears = bay_geometry()
    c = rbox(bx - 6.4, by, bx + bw + 6.4, by + bh, 0, 1.2, 2.0)
    for (x, y) in ears:
        c = c.cut(cyl(x, y, SCREW_CLEAR, -0.01, 1.3))
    c = c.cut(rbox(bx + bw / 2 - 12, by + bh / 2 - 1, bx + bw / 2 + 12, by + bh / 2 + 1,
                   0.8, 1.3))                     # "battery inside" groove, by touch
    return c.translate((-bx, -by, 0))


def make_splice():
    s = rbox(0, 0, 30.0, 12.0, 0, 4.0, 2.0)
    for x in (6.0, 24.0):
        s = s.cut(cyl(x, 6.0, SCREW_PILOT, -0.01, 3.6))
    return s


# ============================================================== top plate
def plate_outline_solid(z0, z1, inset):
    """Board outline (rounded, with the top-left cut corner) shrunk by `inset`."""
    W, H = BOARD_W - 2 * inset, BOARD_H - 2 * inset
    r = max(CORNER_R - inset, 0.5)
    cut = max(BOARD_CUT - inset * (2 - SQ2), 1.0)   # same 45-degree line, moved inward
    wp = cq.Workplane("XY").workplane(offset=z0)
    wp = outline(wp, BOARD_W / 2, BOARD_H / 2, W, H, r, cut)
    return wp.extrude(z1 - z0)


def make_plate():
    """Top plate. Prints FACE DOWN (the side the child touches is on the bed)."""
    inset = WALL + PLATE_GAP
    p = plate_outline_solid(PLATE_UNDER, CASE_TOP, inset)

    # --- support lattice over the main PCBs (rests on the PCB top)
    for (x0, y0, x1, y1) in (PCB_L, PCB_D):
        p = p.union(rbox(x0 + 0.5, y0 + 0.5, x1 - 0.5, y1 - 0.5, MAIN_PCB_TOP,
                         PLATE_UNDER + 0.01, 1.0))
    # --- practice + CHECK area: ribs down to the practice PCB
    x0, y0, x1, y1 = PCB_P
    p = p.union(rbox(x0 + 0.5, y0 + 0.5, x1 - 0.5, y1 - 0.5, PRAC_PCB_TOP + 0.0,
                     PLATE_UNDER + 0.01, 1.0))

    # --- holes and guides for the keys
    for _, x, y in letter_keys() + digit_keys():
        p = p.cut(key_prism(x, y, PLATE_UNDER - 0.01, CASE_TOP + 0.01, grow=HOLE_CLEAR))
        p = p.cut(flange_prism(x, y, MAIN_PCB_TOP - 0.01, PLATE_UNDER, extra=GUIDE_CLEAR))
    # --- number-sign pillars come up from the bottom case through these holes
    for sx, sy in sign_centres():
        c = SIGN_CLEAR
        p = p.cut(rbox(sx - SIGN_W / 2 - c, sy - SIGN_H / 2 - c, sx + SIGN_W / 2 + c,
                       sy + SIGN_H / 2 + c, MAIN_PCB_TOP - 0.01, CASE_TOP + 0.01, 1.0 + c))
    # --- practice dots and CHECK
    for _, x, y in practice_dots():
        p = p.cut(cyl(x, y, CAP_D + 0.4, PLATE_UNDER - 0.01, CASE_TOP + 0.01))
        p = p.cut(cyl(x, y, CAP_D + 2.5 + 0.6, PRAC_PCB_TOP - 0.01, PLATE_UNDER))
    p = p.cut(cyl(*CHECK_C, CHECK_D + 0.4, PLATE_UNDER - 0.01, CASE_TOP + 0.01))
    p = p.cut(cyl(*CHECK_C, CHECK_D + 2.5 + 0.6, PRAC_PCB_TOP - 0.01, PLATE_UNDER))

    # --- touch markings (recessed, because the plate prints face down)
    groove = 0.8
    p = p.cut(rbox(8.0, RIDGE_Y - 0.8, BOARD_W - 8.0, RIDGE_Y + 0.8, CASE_TOP - groove,
                   CASE_TOP + 0.01, 0.7))
    cx, cy = PRAC_C
    fw, fh = PRAC_PITCH + CAP_D + 6.0, 2 * PRAC_PITCH + CAP_D + 6.0
    ring = (rbox(cx - fw / 2 - 1.5, cy - fh / 2 - 1.5, cx + fw / 2 + 1.5, cy + fh / 2 + 1.5,
                 CASE_TOP - groove, CASE_TOP + 0.01, 4.0)
            .cut(rbox(cx - fw / 2, cy - fh / 2, cx + fw / 2, cy + fh / 2,
                      CASE_TOP - groove - 0.1, CASE_TOP + 0.1, 3.0)))
    p = p.cut(ring)
    tri = (cq.Workplane("XY").workplane(offset=CASE_TOP - groove)
           .polyline([(cx - fw / 2 + 1.0, cy + fh / 2 - 1.0), (cx - fw / 2 + 6.0, cy + fh / 2 - 1.0),
                      (cx - fw / 2 + 1.0, cy + fh / 2 - 6.0)]).close().extrude(groove + 0.01))
    p = p.cut(tri)                                 # dot-1 corner of the practice cell

    # --- controls PCB: ribs that rest on it (edges + between the parts)
    cx0, cy0, cx1, cy1 = CTRL_PCB
    ribs = [(cx0 + 0.5, cy0 + 0.5, cx1 - 0.5, cy0 + 2.1), (cx0 + 0.5, cy1 - 2.1, cx1 - 0.5, cy1 - 0.5),
            (cx0 + 0.5, cy0 + 0.5, cx0 + 2.1, cy1 - 0.5), (cx1 - 2.1, cy0 + 0.5, cx1 - 0.5, cy1 - 0.5)]
    ribs += [(xm - 0.8, cy0 + 0.5, xm + 0.8, cy1 - 0.5) for xm in (115.0, 145.0, 202.5)]
    for (a, b, c, d) in ribs:
        p = p.union(rbox(a, b, c, d, CTRL_PCB_TOP, PLATE_UNDER + 0.01))
    for (a, b, c, d, h) in (MCU_ZONE, DFP_ZONE):     # keep the modules clear
        p = p.cut(rbox(a - 0.5, b - 0.5, c + 0.5, d + 0.5, CTRL_PCB_TOP - 0.01,
                       CTRL_PCB_TOP + h + 0.5))

    # --- slide switches: captive caps in slots, with touch marks
    #     marks: power = 1 dimple at the ON (right) end + a groove ring round it;
    #     mode = 1 dimple at Learn (left), 2 at Practice (right);
    #     set = 1 at Mixed (left), 2 under the middle (Letters), 3 at Digits (right)
    def dimples(x, y, n, along_y=True):
        nonlocal p
        for j in range(n):
            o = (j - (n - 1) / 2) * 2.0
            px, py = (x, y + o) if along_y else (x + o, y)
            p = p.cut(cyl(px, py, 1.4, CASE_TOP - 0.6, CASE_TOP + 0.01))

    sy = SLIDER_Y
    for name, sx, n_pos in SLIDERS:
        L = slider_slot_len(n_pos)
        p = p.cut(rbox(sx - L / 2 - 0.15, sy - SL_W / 2 - 0.15, sx + L / 2 + 0.15,
                       sy + SL_W / 2 + 0.15, PLATE_UNDER - 0.01, CASE_TOP + 0.01, 1.0))
        p = p.cut(rbox(sx - L / 2 - 0.4, sy - SL_W / 2 - SL_FLANGE - 0.4, sx + L / 2 + 0.4,
                       sy + SL_W / 2 + SL_FLANGE + 0.4, CTRL_PCB_TOP - 0.01, PLATE_UNDER, 0.8))
        left, right = sx - L / 2 - 2.2, sx + L / 2 + 2.2
        if name == "power":
            dimples(right, sy, 1)
            g = 1.0
            ring = (rbox(sx - L / 2 - 5.0, sy - SL_W / 2 - 4.0, sx + L / 2 + 5.0,
                         sy + SL_W / 2 + 4.0, CASE_TOP - 0.8, CASE_TOP + 0.01, 2.5)
                    .cut(rbox(sx - L / 2 - 5.0 + g, sy - SL_W / 2 - 4.0 + g,
                              sx + L / 2 + 5.0 - g, sy + SL_W / 2 + 4.0 - g,
                              CASE_TOP - 0.9, CASE_TOP + 0.1, 1.5)))
            p = p.cut(ring)
        elif n_pos == 2:
            dimples(left, sy, 1)
            dimples(right, sy, 2)
        else:
            dimples(left, sy, 1)
            dimples(sx, sy - SL_W / 2 - 2.6, 2, along_y=False)
            dimples(right, sy, 3)

    # --- headphone jack hold-down rib
    jl, jw, jh = JACK
    jack_top = FLOOR + JACK_PED + jh
    p = p.union(rbox(JACK_X - 2.0, BOARD_H - WALL - jl + 2.0, JACK_X + 2.0,
                     BOARD_H - WALL - 1.5, jack_top + 0.2, PLATE_UNDER + 0.01))

    # --- speaker grille and speaker locating ring
    gx, gy = SPK_C
    for i in range(-5, 6):
        for j in range(-5, 6):
            x = gx + 2.6 * i + (1.3 if j % 2 else 0.0)
            y = gy + 2.25 * j
            if (x - gx) ** 2 + (y - gy) ** 2 <= SPK_GRILLE_R ** 2:
                p = p.cut(cyl(x, y, 1.5, PLATE_UNDER - 0.01, CASE_TOP + 0.01))
    p = p.union(cyl(gx, gy, SPK_D + 3.2, PLATE_UNDER - 1.2, PLATE_UNDER + 0.01)
                .cut(cyl(gx, gy, SPK_D + 0.6, PLATE_UNDER - 1.3, PLATE_UNDER + 0.02)))

    # --- screw towers (pilot holes for M2 self-tapping screws from below)
    for x, y, pcb_top in SCREWS:
        z0 = pcb_top if pcb_top is not None else FLOOR + 0.2
        p = p.union(cyl(x, y, TOWER_D, z0, PLATE_UNDER + 0.01))
        p = p.cut(cyl(x, y, SCREW_PILOT, z0 - 0.01, PLATE_UNDER - 0.8))
    return p


# ============================================================== bottom shell
def make_shell():
    """Bottom shell: floor, walls, ledge for the plate, bosses, bays and edge openings."""
    outer = plate_outline_solid(0, CASE_TOP, 0.0)
    inner = plate_outline_solid(FLOOR, CASE_TOP + 1, WALL)
    s = outer.cut(inner)
    try:
        s = s.faces(">Z").edges().fillet(0.8)
    except Exception:
        pass
    # ledge that carries the plate edge (45-degree underside, prints without supports)
    ledge = (plate_outline_solid(PLATE_UNDER - 1.2, PLATE_UNDER, WALL - 0.01)
             .cut(plate_outline_solid(PLATE_UNDER - 1.3, PLATE_UNDER + 0.1, WALL + 1.2)))
    s = s.union(ledge)

    # floor bosses under every screw point (screw head counterbored from below)
    for x, y, pcb_top in SCREWS:
        if pcb_top is None:
            top = FLOOR + 0.2
        elif pcb_top == MAIN_PCB_TOP:
            top = MAIN_PCB_TOP - PCB_T
        else:
            top = FLOOR
        if top > FLOOR + 0.05:
            s = s.union(cyl(x, y, 6.5, FLOOR - 0.01, top))
        s = s.cut(cyl(x, y, SCREW_CLEAR, -0.01, top + 0.01))
        s = s.cut(cyl(x, y, SCREW_HEAD, -0.01, SCREW_HEAD_H))
    # extra PCB support posts (no screw)
    for x, y in ((80.5, 87.0), (156.5, 65.0), (194.0, 87.0), (23.5, 87.0), (118.5, 87.0),
                 (42.0, 15.0), (117.0, 15.0), (192.0, 15.0), (242.0, 15.0)):
        s = s.union(cyl(x, y, 4.5, FLOOR - 0.01, MAIN_PCB_TOP - PCB_T))

    # number-sign pillars (the signs are printed on their tops)
    for sx, sy in sign_centres():
        s = s.union(make_sign_pillar(sx, sy))

    # battery bay: walls + cover screw bosses on ears outside the walls
    bx, by, bw, bh, ears = bay_geometry()
    bay_h = FLOOR + BAT[2] * 1.1 + 1.0
    s = s.union(rbox(bx, by, bx + bw, by + bh, FLOOR - 0.01, bay_h, 2.0)
                .cut(rbox(bx + 1.2, by + 1.2, bx + bw - 1.2, by + bh - 1.2, FLOOR, bay_h + 1)))
    for (x, y) in ears:
        s = s.union(cyl(x, y, 5.0, FLOOR - 0.01, bay_h))
        s = s.cut(cyl(x, y, SCREW_PILOT, FLOOR + 0.4, bay_h + 0.01))
    # wire exit from the bay
    s = s.cut(rbox(bx + bw - 1.3, by + bh / 2 - 3, bx + bw + 0.1, by + bh / 2 + 3, FLOOR + 0.4,
                   bay_h + 0.1))

    # speaker cup
    gx, gy = SPK_C
    cup_top = PLATE_UNDER - 1.2 - SPK_T - 0.3
    s = s.union(cyl(gx, gy, SPK_D - 1.0, FLOOR - 0.01, cup_top)
                .cut(cyl(gx, gy, SPK_D - 4.0, FLOOR, cup_top + 0.1)))

    # pin-relief pockets under the practice PCB's latching switches and CHECK
    for _, x, y in practice_dots():
        s = s.cut(rbox(x - 3.6, y - 3.6, x + 3.6, y + 3.6, FLOOR - 0.9, FLOOR + 0.01, 0.5))
    cxk, cyk = CHECK_C
    s = s.cut(rbox(cxk - 4.5, cyk - 4.5, cxk + 4.5, cyk + 4.5, FLOOR - 0.9, FLOOR + 0.01, 0.5))

    # posts under the controls PCB (no screw)
    for x, y in ((115.0, 112.0), (115.0, 126.0), (202.5, 112.0), (202.5, 127.0),
                 (222.5, 112.0)):
        s = s.union(cyl(x, y, 4.5, FLOOR - 0.01, CTRL_PCB_TOP - PCB_T))

    yin = BOARD_H - WALL                                 # inner face of the back wall
    # USB-C charger: cradle on the floor against the back wall. The front wall takes the
    # push when a cable goes in. Stick the module down with foam tape.
    cl, cw, ct, uh = CHG
    x0, x1 = USB_X - cw / 2 - 0.3, USB_X + cw / 2 + 0.3
    yf = yin - cl - 0.3
    s = s.union(rbox(x0 - 1.2, yf - 1.2, x1 + 1.2, yin + 0.01, FLOOR - 0.01, FLOOR + 2.0, 0.6)
                .cut(rbox(x0, yf, x1, yin + 0.1, FLOOR, FLOOR + 2.1)))
    zc = FLOOR + ct + uh / 2                             # USB-C centre height
    usb = rbox(USB_X - 4.8, yin - 0.5, USB_X + 4.8, BOARD_H + 0.5, zc - uh / 2 - 0.25,
               zc + uh / 2 + 0.3).edges("|Y").fillet(1.3)
    s = s.cut(usb)
    rec = rbox(USB_X - 6.3, BOARD_H - 1.4, USB_X + 6.3, BOARD_H + 0.5, zc - 3.2,
               zc + 3.2).edges("|Y").fillet(2.0)         # thins the wall for the plug
    s = s.cut(rec)

    # 3.5 mm headphone jack: side walls, a stop behind it, and two rails under it
    # (its pins and wires pass between the rails). The plate holds it down.
    jl, jw, jh = JACK
    jx0, jx1 = JACK_X - jw / 2 - 0.2, JACK_X + jw / 2 + 0.2
    jf = yin - jl - 0.2
    s = s.union(rbox(jx0 - 1.0, jf - 1.2, jx1 + 1.0, yin + 0.01, FLOOR - 0.01,
                     FLOOR + JACK_PED + 3.5, 0.5)
                .cut(rbox(jx0, jf, jx1, yin + 0.1, FLOOR, FLOOR + 10)))
    for rx in (jx0, jx1 - 1.2):
        s = s.union(rbox(rx, jf, rx + 1.2, yin, FLOOR - 0.01, FLOOR + JACK_PED))
    zj = FLOOR + JACK_PED + jh / 2
    s = s.cut(cq.Workplane("XZ").workplane(offset=-(BOARD_H + 0.5)).center(JACK_X, zj)
              .circle(3.3).extrude(WALL + 1.0))

    # volume dial pot: a pedestal and side guides; the body sits partly in a wall
    # window and the wheel rim comes 0.8 mm out of the right side.
    # ROUGH: fit this to the real part once it's bought.
    vx, vy = VOL_C
    vb, vbh = VOL_BODY
    wd, wt = VOL_WHEEL
    ped = VOL_PED
    s = s.union(rbox(vx - vb / 2, vy - vb / 2, BOARD_W - WALL + 0.01, vy + vb / 2,
                     FLOOR - 0.01, FLOOR + ped))
    for sgn in (-1, 1):
        y0 = vy + sgn * (vb / 2 + 0.3)
        s = s.union(rbox(vx - vb / 2, min(y0, y0 + sgn * 1.2), BOARD_W - WALL + 0.01,
                         max(y0, y0 + sgn * 1.2), FLOOR - 0.01, FLOOR + ped + 2.0))
    zw0 = FLOOR + ped + vbh                              # wheel bottom
    s = s.cut(rbox(BOARD_W - WALL - 0.5, vy - vb / 2 - 0.3, BOARD_W + 0.5, vy + vb / 2 + 0.3,
                   FLOOR + ped - 0.01, zw0 + wt + 0.4))   # wall window (body + wheel)
    s = s.cut(rbox(BOARD_W - WALL - 0.5, vy - 7.6, BOARD_W + 0.5, vy + 7.6,
                   zw0 - 0.3, zw0 + wt + 0.4, 0.0))       # longer slot for the wheel

    # rubber-foot recesses
    for x, y in ((18.0, 18.0), (BOARD_W - 18.0, 18.0), (28.0, BOARD_H - 18.0),
                 (BOARD_W - 18.0, BOARD_H - 18.0)):
        s = s.cut(cyl(x, y, 10.2, -0.01, 0.6))

    # splice bosses (only used when split)
    if SPLIT:
        # the splice bar sits on the floor across the seam; screws come up from below
        for y in SPLICE_Y:
            for x in (X_SHELL_SPLIT - 9.0, X_SHELL_SPLIT + 9.0):
                s = s.cut(cyl(x, y, SCREW_CLEAR, -0.01, FLOOR + 0.02))
                s = s.cut(cyl(x, y, SCREW_HEAD, -0.01, 0.9))
    return s


# ============================================== bought parts (placeholders)
def bought_parts():
    """Simple blocks for parts we buy, so we can check clashes and draw sections."""
    parts = []
    for (x0, y0, x1, y1), top in ((PCB_L, MAIN_PCB_TOP), (PCB_D, MAIN_PCB_TOP),
                                  (PCB_P, PRAC_PCB_TOP)):
        board = rbox(x0, y0, x1, y1, top - PCB_T, top)
        if (x0, y0, x1, y1) == PCB_D:                 # cut-outs for the sign pillars
            c = SIGN_PCB_CLEAR
            for sx, sy in sign_centres():
                board = board.cut(rbox(sx - SIGN_W / 2 - c, sy - SIGN_H / 2 - c,
                                       sx + SIGN_W / 2 + c, sy + SIGN_H / 2 + c,
                                       top - PCB_T - 1, top + 1, 1.0))
        parts.append(("pcb", board))
    for _, x, y in letter_keys() + digit_keys():
        sw = rbox(x - 3, y - 3, x + 3, y + 3, MAIN_PCB_TOP, MAIN_PCB_TOP + 3.5)
        sw = sw.union(cyl(x, y, TACT_ACT_D, MAIN_PCB_TOP + 3.49, MAIN_PCB_TOP + TACT_H))
        parts.append(("switch", sw))
    for _, x, y in practice_dots():
        sw = rbox(x - LATCH_BODY / 2, y - LATCH_BODY / 2, x + LATCH_BODY / 2, y + LATCH_BODY / 2,
                  PRAC_PCB_TOP, PRAC_PCB_TOP + LATCH_BODY_H)
        sw = sw.union(rbox(x - LATCH_STEM[0] / 2, y - LATCH_STEM[1] / 2, x + LATCH_STEM[0] / 2,
                           y + LATCH_STEM[1] / 2, PRAC_PCB_TOP + LATCH_BODY_H - 0.01,
                           PRAC_PCB_TOP + LATCH_H))
        parts.append(("switch", sw))
    cxk, cyk = CHECK_C
    sw = rbox(cxk - 3, cyk - 3, cxk + 3, cyk + 3, PRAC_PCB_TOP, PRAC_PCB_TOP + 3.5)
    sw = sw.union(cyl(cxk, cyk, TACT_ACT_D, PRAC_PCB_TOP + 3.49, PRAC_PCB_TOP + CHECK_TACT_H))
    parts.append(("switch", sw))
    bx, by = BAT_BAY
    parts.append(("battery", rbox(bx + 2.7, by + 3.2, bx + 2.7 + BAT[0], by + 3.2 + BAT[1],
                                  FLOOR + 0.3, FLOOR + 0.3 + BAT[2], 1.0)))
    gx, gy = SPK_C
    cup_top = PLATE_UNDER - 1.2 - SPK_T - 0.3
    parts.append(("speaker", cyl(gx, gy, SPK_D, cup_top, cup_top + SPK_T)))

    # controls PCB with its 3 slide switches (lever shown at position 1, the left end)
    x0, y0, x1, y1 = CTRL_PCB
    parts.append(("pcb", rbox(x0, y0, x1, y1, CTRL_PCB_TOP - PCB_T, CTRL_PCB_TOP)))
    fx, fy, fz = SLIDE_FRAME
    lx, ly, lz = SLIDE_LEVER
    for name, sx, n_pos in SLIDERS:
        lev = sx - SLIDE_TRAVEL * (n_pos - 1) / 2
        sw = rbox(sx - fx / 2, SLIDER_Y - fy / 2, sx + fx / 2, SLIDER_Y + fy / 2,
                  CTRL_PCB_TOP, CTRL_PCB_TOP + fz)
        sw = sw.union(rbox(lev - lx / 2, SLIDER_Y - ly / 2, lev + lx / 2, SLIDER_Y + ly / 2,
                           CTRL_PCB_TOP + fz - 0.01, CTRL_PCB_TOP + fz + lz))
        parts.append(("switch", sw))
    for (a, b, c, d, h) in (MCU_ZONE, DFP_ZONE):
        parts.append(("module", rbox(a, b, c, d, CTRL_PCB_TOP, CTRL_PCB_TOP + h)))
    # charger module and its USB-C receptacle
    cl, cw, ct, uh = CHG
    yin = BOARD_H - WALL
    chg = rbox(USB_X - cw / 2, yin - cl, USB_X + cw / 2, yin, FLOOR, FLOOR + ct)
    chg = chg.union(rbox(USB_X - 4.47, yin - 7.35, USB_X + 4.47, yin, FLOOR + ct - 0.01,
                         FLOOR + ct + uh))
    parts.append(("module", chg))
    jl, jw, jh = JACK
    parts.append(("module", rbox(JACK_X - jw / 2, yin - jl, JACK_X + jw / 2, yin,
                                 FLOOR + JACK_PED, FLOOR + JACK_PED + jh)))
    vx, vy = VOL_C
    vb, vbh = VOL_BODY
    wd, wt = VOL_WHEEL
    z0 = FLOOR + VOL_PED
    pot = rbox(vx - vb / 2, vy - vb / 2, vx + vb / 2, vy + vb / 2, z0, z0 + vbh)
    pot = pot.union(cyl(vx, vy, wd, z0 + vbh - 0.01, z0 + vbh + wt))
    parts.append(("module", pot))
    return parts


def assembly(plate, shell):
    """Every solid in its assembled position: (category, name, solid)."""
    items = [("shell", "shell", shell), ("plate", "top_plate", plate)]
    for ch, x, y in letter_keys():
        items.append(("key", f"key_{ch}", make_key(ch).translate((x, y, KEY_BOTTOM))))
    for d, x, y in digit_keys():
        ch = "abcdefghij"[DIGITS.index(d)]
        items.append(("key", f"digit_{d}", make_key(ch).translate((x, y, KEY_BOTTOM))))
    cap_bottom = PLATE_UNDER - FLANGE_GAP - 1.0
    for n, x, y in practice_dots():
        items.append(("cap", f"cap_{n}", make_practice_cap().translate((x, y, cap_bottom))))
    items.append(("cap", "check", make_check_cap().translate((*CHECK_C, cap_bottom))))
    bx, by = BAT_BAY
    bay_h = FLOOR + BAT[2] * 1.1 + 1.0
    items.append(("cover", "battery_cover", make_battery_cover().translate((bx, by, bay_h))))
    for name, sx, n_pos in SLIDERS:          # caps at position 1 (left end), like the levers
        x = sx - SLIDE_TRAVEL * (n_pos - 1) / 2
        items.append(("slider", f"slider_{name}",
                      make_slider_cap().translate((x, SLIDER_Y, SL_BOTTOM))))
    if SPLIT:
        for k, y in enumerate(SPLICE_Y):
            items.append(("splice", f"splice_{k}",
                          make_splice().translate((X_SHELL_SPLIT - 15.0, y - 6.0, FLOOR))))
    for i, (cat, solid) in enumerate(bought_parts()):
        items.append((cat, f"{cat}_{i}", solid))
    return items


def clash_check(items):
    """Report overlapping volume between parts that must not touch."""
    pairs = [("key", "plate"), ("key", "switch"), ("key", "shell"),
             ("cap", "plate"), ("cap", "switch"), ("plate", "switch"), ("plate", "battery"),
             ("plate", "speaker"), ("cover", "plate"), ("cover", "battery"),
             ("pcb", "shell"), ("plate", "shell"), ("battery", "shell"),
             ("pcb", "plate"), ("switch", "shell"),
             ("slider", "plate"), ("slider", "switch"), ("slider", "module"),
             ("module", "plate"), ("module", "shell"), ("module", "battery"),
             ("module", "cover"), ("module", "speaker"),
             ("splice", "plate"), ("splice", "pcb"), ("splice", "module"),
             ("splice", "shell"), ("cover", "pcb")]
    by_cat = {}
    for cat, name, solid in items:
        by_cat.setdefault(cat, []).append((name, solid))
    problems = []
    for a, b in pairs:
        for na, sa in by_cat.get(a, []):
            ba = sa.val().BoundingBox()
            for nb, sb in by_cat.get(b, []):
                bb = sb.val().BoundingBox()
                if (ba.xmax < bb.xmin or bb.xmax < ba.xmin or ba.ymax < bb.ymin or
                        bb.ymax < ba.ymin or ba.zmax < bb.zmin or bb.zmax < ba.zmin):
                    continue
                v = sum(s.Volume() for s in sa.intersect(sb).solids().vals())
                if v > 0.01:
                    problems.append((na, nb, round(v, 3)))
    return problems


def section_polys(items, axis, value, window):
    """Cut every part with a plane (x = value or y = value) and return 2D polygons."""
    big = 1000.0
    lo, hi = window
    if axis == "y":
        slab = rbox(lo, value - 0.005, hi, value + 0.005, -big, big)
    else:
        slab = rbox(value - 0.005, lo, value + 0.005, hi, -big, big)
    out = []
    for cat, name, solid in items:
        bb = solid.val().BoundingBox()
        if axis == "y" and not (bb.ymin <= value <= bb.ymax):
            continue
        if axis == "x" and not (bb.xmin <= value <= bb.xmax):
            continue
        try:
            cut = solid.intersect(slab)
            faces = cut.faces(">Y" if axis == "y" else ">X").vals()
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
                # chain the edges end to start (edges may run either way round)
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
                pts = [(round(a, 3), round(b, 3)) for a, b in pts]
                out.append(dict(cat=cat, name=name, hole=hole, pts=pts))
    return out


# ================================================================== export
def split_x(solid, x):
    big = 1000.0
    left = solid.intersect(rbox(-big, -big, x, big, -big, big))
    right = solid.intersect(rbox(x, -big, big, big, -big, big))
    return left, right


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
    step_dir, stl_dir = os.path.join(OUT, "step"), os.path.join(OUT, "stl")
    os.makedirs(step_dir, exist_ok=True)
    os.makedirs(stl_dir, exist_ok=True)
    dirs = (step_dir, stl_dir)
    info = {}
    for ch in PAT:
        qty = 2 if ch in "abcdefghij" else 1
        note = (f"also used as digit {DIGITS['abcdefghij'.index(ch)]}" if qty == 2 else "")
        export(f"key_{ch}", make_key(ch), info, qty, "top up. " + note, dirs)
    export("practice_cap", make_practice_cap(), info, 6, "top up", dirs)
    export("check_cap", make_check_cap(), info, 1, "top up", dirs)
    export("slider_cap", make_slider_cap(), info, 3, "flange down", dirs)
    export("battery_cover", make_battery_cover(), info, 1, "flat", dirs)
    if SPLIT:
        export("splice_bar", make_splice(), info, 2, "flat", dirs)
    if not small_only:
        plate = make_plate()
        shell = make_shell()

        def face_down(wp):     # plate printed with the touch side on the bed
            return wp.rotate((0, 0, 0), (1, 0, 0), 180).translate((0, 0, CASE_TOP))

        if SPLIT:
            pl, pr = split_x(plate, X_PLATE_SPLIT)
            sl, sr = split_x(shell, X_SHELL_SPLIT)
            export("top_plate_left", face_down(pl), info, 1, "FACE DOWN (as exported)", dirs)
            export("top_plate_right", face_down(pr), info, 1, "FACE DOWN (as exported)", dirs)
            export("shell_left", sl, info, 1, "floor down", dirs)
            export("shell_right", sr, info, 1, "floor down", dirs)
        else:
            export("top_plate", face_down(plate), info, 1, "FACE DOWN (as exported)", dirs)
            export("shell", shell, info, 1, "floor down", dirs)
        # whole-board STEP in assembled position, for viewing in any CAD tool
        items = assembly(plate, shell)
        asm = cq.Assembly()
        for cat, name, solid in items:
            asm.add(solid, name=name)
        asm.export(os.path.join(step_dir, "ASSEMBLY_sparsh.step"))
        if "--check" in sys.argv or True:
            problems = clash_check(items)
            with open(os.path.join(OUT, "clash_report.json"), "w") as f:
                json.dump(problems, f, indent=1)
            print(f"clash check: {len(problems)} overlaps")
            for p in problems[:40]:
                print("  ", p)
        secs = {
            "digit_row_y15": section_polys(items, "y", DIG_Y, (0, 75)),
            "letters_row_y98": section_polys(items, "y", 98.0, (0, 70)),
            "column_x33": section_polys(items, "x", 33.0, (0, BOARD_H)),
            "practice_x213": section_polys(items, "x", 213.0, (0, BOARD_H)),
        }
        with open(os.path.join(OUT, "sections.json"), "w") as f:
            json.dump(secs, f)
        # instance list for the preview renderer
        inst = []
        for ch, x, y in letter_keys():
            inst.append(dict(stl=f"key_{ch}", t=[x, y, KEY_BOTTOM], cat="key"))
        for d, x, y in digit_keys():
            ch = "abcdefghij"[DIGITS.index(d)]
            inst.append(dict(stl=f"key_{ch}", t=[x, y, KEY_BOTTOM], cat="key"))
        cap_bottom = PLATE_UNDER - FLANGE_GAP - 1.0
        for n, x, y in practice_dots():
            inst.append(dict(stl="practice_cap", t=[x, y, cap_bottom], cat="cap"))
        inst.append(dict(stl="check_cap", t=[*CHECK_C, cap_bottom], cat="check"))
        for name, sx, n_pos in SLIDERS:
            x = sx - SLIDE_TRAVEL * (n_pos - 1) / 2
            inst.append(dict(stl="slider_cap", t=[x, SLIDER_Y, SL_BOTTOM], cat="slider",
                             name=name))
        if SPLIT:
            for y in SPLICE_Y:
                inst.append(dict(stl="splice_bar", t=[X_SHELL_SPLIT - 15.0, y - 6.0, FLOOR],
                                 cat="splice"))
        # bought parts as simple blocks, one reference STL per kind (not for printing)
        ref_dir = os.path.join(OUT, "ref")
        os.makedirs(ref_dir, exist_ok=True)
        by_cat = {}
        for cat, solid in bought_parts():
            by_cat.setdefault(cat, []).append(solid.val())
        for cat, solids in by_cat.items():
            cq.exporters.export(cq.Workplane("XY").newObject(solids),
                                os.path.join(ref_dir, f"{cat}.stl"), tolerance=0.05,
                                angularTolerance=0.3)
            inst.append(dict(stl=f"ref/{cat}", t=[0, 0, 0], cat=cat))
        names = (["top_plate_left", "top_plate_right"] if SPLIT else ["top_plate"])
        for nm in names:
            inst.append(dict(stl=nm, t=[0, 0, 0], cat="plate", flip_z=CASE_TOP))
        for nm in (["shell_left", "shell_right"] if SPLIT else ["shell"]):
            inst.append(dict(stl=nm, t=[0, 0, 0], cat="shell"))
        bx, by = BAT_BAY
        inst.append(dict(stl="battery_cover", t=[bx, by, FLOOR + BAT[2] * 1.1 + 1.0],
                         cat="cover"))
        layout = dict(instances=inst, board=[BOARD_W, BOARD_H, CASE_TOP],
                      pcbs=[list(PCB_L) + [MAIN_PCB_TOP], list(PCB_D) + [MAIN_PCB_TOP],
                            list(PCB_P) + [PRAC_PCB_TOP]],
                      battery=[bx + 2.7, by + 3.2, BAT[0], BAT[1], BAT[2], FLOOR + 0.3],
                      speaker=[*SPK_C, SPK_D, SPK_T, PLATE_UNDER - 1.2 - SPK_T - 0.3],
                      signs=[[sx, sy, SIGN_W, SIGN_H] for sx, sy in sign_centres()],
                      controls=dict(
                          sliders=[[n, x, SLIDER_Y, k, slider_slot_len(k)]
                                   for n, x, k in SLIDERS],
                          check=list(CHECK_C), practice=list(PRAC_C),
                          usb=[USB_X, BOARD_H, FLOOR + CHG[2] + CHG[3] / 2],
                          jack=[JACK_X, BOARD_H, FLOOR + JACK_PED + JACK[2] / 2],
                          volume=[BOARD_W, VOL_C[1], FLOOR + VOL_PED + VOL_BODY[1]],
                          speaker=list(SPK_C), battery=list(BAT_BAY),
                          mcu=list(MCU_ZONE), dfp=list(DFP_ZONE)),
                      pcb_t=PCB_T)
        with open(os.path.join(OUT, "assembly.json"), "w") as f:
            json.dump(layout, f, indent=1)
    with open(os.path.join(OUT, "parts.json"), "w") as f:
        json.dump(info, f, indent=1)
    if not small_only:                     # remove print files of parts that no longer exist
        for d, ext in ((stl_dir, ".stl"), (step_dir, ".step")):
            for fn in os.listdir(d):
                stem = fn[:-len(ext)]
                if fn.endswith(ext) and stem not in info and stem != "ASSEMBLY_sparsh":
                    os.remove(os.path.join(d, fn))
                    print("removed stale", fn)
    total = sum(v["grams_petg"] * v["qty"] for v in info.values())
    print(f"total PETG (solid volume, before infill savings): {total:.0f} g")


if __name__ == "__main__":
    main()
