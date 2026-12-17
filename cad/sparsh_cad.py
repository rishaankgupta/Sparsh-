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

# --- printing: set SPLIT = False if your bed is at least 280 x 165 mm
SPLIT = True
X_PLATE_SPLIT = 156.4               # through gaps in the letter and digit rows
X_SHELL_SPLIT = 120.0               # offset from the plate split, so the plate bridges it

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
MODE_C, SET_C = (100.0, 135.0), (140.0, 135.0)
SPK_C, SPK_GRILLE_R, SPK_D, SPK_T = (244.0, 138.0), 13.0, 30.0, 5.0   # speaker (ASSUMED)
BAT = (65.0, 40.0, 5.0)             # LiPo pack incl. protection board, L x W x T
                                    # (ASSUMED: a "504060" cell is 60 mm + ~5 mm of PCM)
BAT_BAY = (9.8, 109.6)              # bay corner (outside of bay walls)
BAY_IN = (68.0, 44.0)               # bay inside size: pack + room for wires and foam
USB_X, JACK_X = 105.0, 175.0        # on the back wall
POWER_Y, VOL_Y = 130.0, 118.0       # on the left / right walls

PCB_L = (5.5, 44.0, 202.5, 108.0)   # x0, y0, x1, y1
PCB_D = (8.0, 5.0, 254.0, 25.0)
PCB_P = (204.0, 43.0, 271.0, 105.0)

# --- key piece
KEY_UP = 1.0                        # key top above the plate
KEY_TOP = CASE_TOP + KEY_UP         # 13.5
KEY_TOP_T = 1.6
FLANGE_W = 1.0                      # key flange overhang (stops pull-out)
FLANGE_GAP = 0.2                    # flange to plate underside at rest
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
    (90.0, 112.0, None), (150.0, 152.0, None), (205.0, 152.0, None), (268.0, 120.0, None),
    (6.5, 8.0, None), (270.0, 8.0, None), (150.0, 112.0, None), (95.0, 154.0, None),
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


TILE_W, TILE_H = 5.2, 9.0            # number-sign tile top (dots span 3.9 x 6.3)
TILE_FL = 1.0                        # tile flange, top and bottom edges only


def make_tile():
    """Number-sign tile (dots 3-4-5-6). Sits in the top plate, rests on the digits PCB,
    so it can't be pushed in or pulled out. Prints top-up without supports."""
    w, h = TILE_W, TILE_H
    z_ch = PLATE_UNDER - 0.8 - TILE_FL            # chamfer starts here
    base = rbox(-w / 2, -h / 2, w / 2, h / 2, MAIN_PCB_TOP, z_ch + 0.01, 1.0)
    cham = (cq.Workplane("XY").workplane(offset=z_ch)
            .rect(w, h).workplane(offset=TILE_FL).rect(w, h + 2 * TILE_FL).loft())
    flange = rbox(-w / 2, -h / 2 - TILE_FL, w / 2, h / 2 + TILE_FL,
                  PLATE_UNDER - 0.8, PLATE_UNDER, 0.8)
    top = rbox(-w / 2, -h / 2, w / 2, h / 2, PLATE_UNDER - 0.01, CASE_TOP, 1.0)
    top = top.faces(">Z").edges().fillet(0.3)
    t = base.union(cham).union(flange).union(top)
    t = add_dots(t, 0, 0, CASE_TOP, NUM_SIGN)
    return t.translate((0, 0, -MAIN_PCB_TOP))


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


def make_slide_knob():
    """Push-on knob for a slide-switch lever (lever ASSUMED 2.0 x 1.5 mm)."""
    k = rbox(-3.5, -2.5, 3.5, 2.5, 0, 4.0, 1.2)
    k = k.faces(">Z").edges().fillet(0.8)
    k = k.cut(rbox(-1.1, -0.85, 1.1, 0.85, -0.01, 3.0))
    for dx in (-2.2, 0.0, 2.2):                  # grip ridges
        k = k.union(rbox(dx - 0.35, -2.5, dx + 0.35, 2.5, 4.0 - 0.01, 4.5))
    return k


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
    # --- number-sign tiles: hole in the skin, and an opening below that joins the
    #     key's opening (the tile and key don't touch: 1.2 mm apart)
    for _, x, y in digit_keys():
        tx = x + NS_DX
        p = p.cut(rbox(tx - TILE_W / 2 - 0.15, y - TILE_H / 2 - 0.15, tx + TILE_W / 2 + 0.15,
                       y + TILE_H / 2 + 0.15, PLATE_UNDER - 0.01, CASE_TOP + 0.01, 1.0))
        p = p.cut(rbox(tx - TILE_W / 2 - 0.3, y - TILE_H / 2 - TILE_FL - 0.3,
                       x - KEY_W / 2, y + TILE_H / 2 + TILE_FL + 0.3,
                       MAIN_PCB_TOP - 0.01, PLATE_UNDER, 0.0))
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

    # --- slide switches: slot + 1, 2 or 3 dimples per position
    for (sx, sy), n_pos in ((MODE_C, 2), (SET_C, 3)):
        span = 4.0 * (n_pos - 1)
        p = p.cut(rbox(sx - span / 2 - 1.6, sy - 1.6, sx + span / 2 + 1.6, sy + 1.6,
                       PLATE_UNDER - 0.01, CASE_TOP + 0.01, 0.8))
        for k in range(n_pos):
            px = sx - span / 2 + 4.0 * k
            for j in range(k + 1):
                p = p.cut(cyl(px + (j - k / 2) * 2.4, sy - 4.5, 1.6, CASE_TOP - 0.6,
                              CASE_TOP + 0.01))
        p = p.union(rbox(sx - span / 2 - 4.5, sy - 4.0, sx + span / 2 + 4.5, sy + 4.0,
                         PLATE_UNDER - 3.0, PLATE_UNDER + 0.01, 0.5)
                    .cut(rbox(sx - span / 2 - 3.0, sy - 2.6, sx + span / 2 + 3.0, sy + 2.6,
                              PLATE_UNDER - 3.1, PLATE_UNDER + 0.02)))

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

    # edge openings
    usb = rbox(USB_X - 5.0, BOARD_H - WALL - 0.5, USB_X + 5.0, BOARD_H + 0.5,
               FLOOR + 1.5, FLOOR + 1.5 + 4.2).edges("|Y").fillet(1.4)
    s = s.cut(usb)                                                            # USB-C
    s = s.cut(cq.Workplane("XZ").workplane(offset=-(BOARD_H + 0.5)).center(JACK_X, 6.0)
              .circle(3.3).extrude(WALL + 1.0))                               # 3.5 mm jack
    s = s.cut(rbox(-0.5, POWER_Y - 4.5, WALL + 0.5, POWER_Y + 4.5, 4.5, 8.0, 0.8))   # power
    s = s.cut(rbox(BOARD_W - WALL - 0.5, VOL_Y - 7.0, BOARD_W + 0.5, VOL_Y + 7.0,
                   3.5, 9.5, 1.0))                                            # volume wheel

    # rubber-foot recesses
    for x, y in ((18.0, 18.0), (BOARD_W - 18.0, 18.0), (28.0, BOARD_H - 18.0),
                 (BOARD_W - 18.0, BOARD_H - 18.0)):
        s = s.cut(cyl(x, y, 10.2, -0.01, 0.6))

    # splice bosses (only used when split)
    if SPLIT:
        # the splice bar sits on the floor across the seam; screws come up from below
        for y in (34.5, 119.5):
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
        parts.append(("pcb", rbox(x0, y0, x1, y1, top - PCB_T, top)))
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
    return parts


def assembly(plate, shell):
    """Every solid in its assembled position: (category, name, solid)."""
    items = [("shell", "shell", shell), ("plate", "top_plate", plate)]
    for ch, x, y in letter_keys():
        items.append(("key", f"key_{ch}", make_key(ch).translate((x, y, KEY_BOTTOM))))
    for d, x, y in digit_keys():
        ch = "abcdefghij"[DIGITS.index(d)]
        items.append(("key", f"digit_{d}", make_key(ch).translate((x, y, KEY_BOTTOM))))
        items.append(("tile", f"tile_{d}", make_tile().translate((x + NS_DX, y, MAIN_PCB_TOP))))
    cap_bottom = PLATE_UNDER - FLANGE_GAP - 1.0
    for n, x, y in practice_dots():
        items.append(("cap", f"cap_{n}", make_practice_cap().translate((x, y, cap_bottom))))
    items.append(("cap", "check", make_check_cap().translate((*CHECK_C, cap_bottom))))
    bx, by = BAT_BAY
    bay_h = FLOOR + BAT[2] * 1.1 + 1.0
    items.append(("cover", "battery_cover", make_battery_cover().translate((bx, by, bay_h))))
    for i, (cat, solid) in enumerate(bought_parts()):
        items.append((cat, f"{cat}_{i}", solid))
    return items


def clash_check(items):
    """Report overlapping volume between parts that must not touch."""
    pairs = [("key", "plate"), ("key", "switch"), ("key", "shell"), ("tile", "plate"),
             ("cap", "plate"), ("cap", "switch"), ("plate", "switch"), ("plate", "battery"),
             ("plate", "speaker"), ("cover", "plate"), ("cover", "battery"),
             ("pcb", "shell"), ("plate", "shell"), ("battery", "shell"), ("tile", "key")]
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
    export("number_sign_tile", make_tile(), info, 10, "top up", dirs)
    export("practice_cap", make_practice_cap(), info, 6, "top up", dirs)
    export("check_cap", make_check_cap(), info, 1, "top up", dirs)
    export("slide_knob", make_slide_knob(), info, 2, "top up", dirs)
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
            inst.append(dict(stl="number_sign_tile", t=[x + NS_DX, y, MAIN_PCB_TOP], cat="tile"))
        cap_bottom = PLATE_UNDER - FLANGE_GAP - 1.0
        for n, x, y in practice_dots():
            inst.append(dict(stl="practice_cap", t=[x, y, cap_bottom], cat="cap"))
        inst.append(dict(stl="check_cap", t=[*CHECK_C, cap_bottom], cat="check"))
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
                      pcb_t=PCB_T)
        with open(os.path.join(OUT, "assembly.json"), "w") as f:
            json.dump(layout, f, indent=1)
    with open(os.path.join(OUT, "parts.json"), "w") as f:
        json.dump(info, f, indent=1)
    total = sum(v["grams_petg"] * v["qty"] for v in info.values())
    print(f"total PETG (solid volume, before infill savings): {total:.0f} g")


if __name__ == "__main__":
    main()
