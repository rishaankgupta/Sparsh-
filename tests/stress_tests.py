#!/usr/bin/env python3
"""
Sparsh stress tests: the numbers behind docs/DESIGN_REVIEW.md.

Reads every size straight from ../cad/sparsh_cad.py (CadQuery is not needed for this),
so the tests always match the CAD. Each input is DS (datasheet), ASSUMED or CHOSEN.
Exit code 1 if any hard check fails.     Run: python tests/stress_tests.py
"""
import math
import os
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "cad"))
sys.modules.setdefault("cadquery", types.ModuleType("cadquery"))   # stub: geometry not needed
import sparsh_cad as C  # noqa: E402

FAILS, WARNS = [], []


def check(ok, text):
    print(("  PASS  " if ok else "  FAIL  ") + text)
    if not ok:
        FAILS.append(text)


def warn(text):
    """Known limitation that design can't remove: needs maintenance or a real-world test."""
    print("  WARN  " + text)
    WARNS.append(text)


def head(t):
    print("\n" + "=" * 78 + "\n" + t + "\n" + "=" * 78)


# ---------------------------------------------------------------- 1 stack-up
head("1. HEIGHT STACK-UP (mm above the table, from the CAD constants)")
print(f"  board surface {C.CASE_TOP}, sheet {C.SHEET_UNDER}-{C.CASE_TOP}, frame web "
      f"{C.WEB_UNDER}-{C.SHEET_UNDER}, circuit boards {C.PCB_BOT}-{C.PCB_TOP}")
check(10.0 <= C.CASE_TOP <= 15.0, f"case thickness {C.CASE_TOP} mm is within the 10-15 mm target")
check(C.KEY_TOP + C.DOT_H <= 15.0, f"tallest key dot at {C.KEY_TOP + C.DOT_H:.1f} mm")
check(C.PCB_BOT - C.FLOOR >= 1.2, f"{C.PCB_BOT - C.FLOOR:.1f} mm under the boards for trimmed "
      "through-hole pins (need >= 1.2)")
flange = C.FLANGE_TOP - C.KEY_BOTTOM
check(flange >= 0.8, f"key flange {flange:.2f} mm thick (prints as >= 4 layers)")
# tact switch must actuate before the key flange could hit anything: nothing below it
check(C.KEY_ACT - C.SOCKET_D_KEY == C.KEY_BOTTOM, "key rests on the switch actuator")
# practice cap on the PB-22E60 latching switch (DS: body 5.0, stem 2.3 above, travel 1.9,
# lock travel 1.0)
stem_up = C.PCB_TOP + C.LATCH_H
body_top = C.PCB_TOP + C.LATCH_BODY_H
cap_top_up = C.CASE_TOP + C.LATCH_DROP
clear_full = (stem_up - C.LATCH_STROKE) - body_top
print(f"  practice dot: released top {cap_top_up:.1f}, latched top "
      f"{cap_top_up - C.LATCH_DROP:.1f} (flush), full press {cap_top_up - C.LATCH_STROKE:.1f}")
check(clear_full >= 0.0, f"cap ceiling clears the switch body at full travel by {clear_full:.2f} "
      "(nominal; worst case with DS tolerances ~0.0)")
check(cap_top_up - stem_up >= 1.2, f"cap top skin above the stem {cap_top_up - stem_up:.1f} mm")
# slider: flange rests just above the switch frame
check(0.2 <= C.SL_REST <= 0.5, f"slider cap lands on the switch frame after {C.SL_REST:.1f} mm "
      "(a hard press doesn't bend the lever)")
lever_in = (C.PCB_TOP + 3.5 + C.SLIDE_LEVER[2]) - C.SL_BOTTOM
check(lever_in >= 1.2, f"slide lever goes {lever_in:.1f} mm into the cap socket")
# battery
cell_top = C.FLOOR + C.FOAM + C.BAT[2]
swell = 0.10 * C.BAT[2]
check(C.BAY_TOP - cell_top >= swell, f"battery: {C.BAY_TOP - cell_top:.1f} mm above the cell "
      f"(10% swelling allowance = {swell:.1f})")
# speaker, charger, modules
check(C.SPK_TOP - C.SPK_T >= C.FLOOR + 0.5, "speaker cup clears the floor")
usb_top = C.FLOOR + C.CHG[2] + C.CHG[3]
check(usb_top <= C.WEB_UNDER, f"USB-C top {usb_top:.1f} is under the frame web {C.WEB_UNDER}")
for name, (a, b, c, d, h) in (("Pico", C.PICO), ("DFPlayer", C.DFP)):
    check(C.PCB_TOP + h <= C.SHEET_UNDER - 0.3, f"{name} top {C.PCB_TOP + h:.1f} below the sheet")
amp_top = C.FLOOR + C.FOAM + C.AMP[4]
check(amp_top <= C.WEB_UNDER - 0.3, f"amplifier module top {amp_top:.1f} under the frame web")

# side volume buttons (right edge) on right-angle switches
sw_top = C.PCB_TOP + C.SIDE_SW[2]
check(sw_top <= C.SHEET_UNDER - 0.3, f"side switch top {sw_top:.1f} below the sheet (4.3 mm body, DS)")
left_proud = C.SC_PROUD - (C.SIDE_GAP + C.SIDE_TRAVEL)
check(left_proud >= 0.3, f"volume button: {C.SC_PROUD} mm proud of the edge (+0.5 mm mark), "
      f"still {left_proud:.2f} mm proud when fully pressed")
grip = C.SC_FLY - 0.2
check(grip >= 1.0, f"volume button can't fall out: its flange overlaps the wall by {grip:.1f} mm "
      "at each end")
z_lo, z_hi = C.SIDE_Z - C.SC_H / 2, C.SIDE_Z + C.SC_H / 2
act_lo, act_hi = C.SIDE_Z - C.SIDE_ACT[2] / 2, C.SIDE_Z + C.SIDE_ACT[2] / 2
check(z_lo <= act_lo - 0.8 and act_hi + 0.8 <= z_hi, "the cap face covers the switch plunger "
      f"even if the real plunger sits 0.8 mm higher or lower (cap z {z_lo:.1f}-{z_hi:.1f})")
# headphone jack
jl, jw, jh = C.JACK_BODY
jx1 = C.BOARD_W - C.JACK_COLLAR[1]
jack_top = C.FLOOR + C.JACK_PCB_T + jh
check(abs(jx1 + C.JACK_COLLAR[1] - C.BOARD_W) < 0.01, "jack collar ends flush with the right edge")
check(jack_top + 0.2 <= C.SHEET_UNDER - 0.5, f"jack top {jack_top:.1f}: the frame web above it "
      f"holds it down with 0.2 mm play ({C.SHEET_UNDER - jack_top - 0.2:.1f} mm of web left)")

# ---------------------------------------------------------------- 2 screws
head("2. SCREWS (M2 x 10 self-tapping, from below)")
tip = C.HEAD_SEAT + C.SCREW_L
engage = tip - C.SHEET_UNDER
cap = C.CASE_TOP - C.PILOT_TOP
print(f"  head seat {C.HEAD_SEAT}, tip {tip:.1f}, pilot ends {C.PILOT_TOP:.1f}")
check(engage >= 1.8, f"thread engagement in the sheet {engage:.1f} mm (about 1 x diameter)")
check(cap >= 0.8, f"{cap:.1f} mm of sheet left above each pilot hole (no bump on the surface)")
check(C.PILOT_TOP > tip, "screw tip stops inside its pilot hole")
tau = 15.0       # ASSUMED shear strength of printed PETG thread roots, MPa (low estimate)
per = tau * math.pi * 2.0 * engage * 0.5   # half the cylinder carries load (ASSUMED)
print(f"  pull-out per screw ~{per:.0f} N (ASSUMED strength), {len(C.SCREWS)} screws -> "
      f"~{per * len(C.SCREWS) / 1000:.1f} kN to rip the sheet off")

# ---------------------------------------------------------------- 3 flex
head("3. SHEET FLEX UNDER A HAND (plate formulas, pessimistic, E PETG = 1500 MPa ASSUMED)")
E, nu = 1500.0, 0.38


def D(t):
    return E * t ** 3 / (12 * (1 - nu ** 2))


def w_center(F, a, b, Dt):
    """Simply supported rectangular plate, central point load (Timoshenko table)."""
    r = max(a, b) / min(a, b)
    table = [(1.0, 0.0116), (1.2, 0.01265), (1.4, 0.01353), (1.6, 0.01422), (2.0, 0.0157),
             (3.0, 0.0169), (99, 0.01851)]
    for (r0, a0), (r1, a1) in zip(table, table[1:]):
        if r0 <= r <= r1:
            alpha = a0 + (a1 - a0) * (r - r0) / (r1 - r0)
            break
    return alpha * F * min(a, b) ** 2 / Dt


D_top = D(C.SHEET_T) + D(C.WEB_T)
bx, by, bw, bh, _ = C.bay_geometry()
D_bat = D(C.SHEET_T) + D(C.SHEET_UNDER - C.BAY_TOP)
gap_bat = C.BAY_TOP - (C.FLOOR + C.FOAM + C.BAT[2] * 1.10)
for F in (20, 50):          # ASSUMED: 20 N firm press, 50 N leaning hand
    w = w_center(F, C.BAY_IN[0], C.BAY_IN[1], D_bat)
    check(w <= gap_bat, f"battery lid ({C.BAY_IN[0]:.0f} x {C.BAY_IN[1]:.0f} span), "
          f"{F} N: {w:.2f} mm vs {gap_bat:.2f} mm gap to a 10%-swollen cell")
w = w_center(50, 27.0, 150.0, D_top)
check(w <= 0.3, f"back strip behind the sliders (27 mm span), 50 N: {w:.2f} mm")
w = w_center(50, 19.0, 240.0, D_top)
check(w <= 0.3, f"strip between digits and letters (19 mm span), 50 N: {w:.2f} mm")
print("  key areas: the frame rests on the boards between every key (spans < 8 mm): negligible")
print("  old v1/v1.1 battery area for comparison (2 mm skin, 89 x 51 mm, edges only): "
      f"{w_center(50, 89, 51, D(2.0)):.1f} mm at 50 N  <- the flaw this version fixes")

# ---------------------------------------------------------------- 4 strength
head("4. SMALL-PART STRENGTH (ASSUMED printed PETG shear strength 10-20 MPa)")
F_plug = 20.0                                       # ASSUMED push when plugging in
h_plug = C.WEB_UNDER - (C.FLOOR + C.JACK_PCB_T + jh / 2)   # jack axis below the tab's root
b_stop, t_stop = jw + 3.4, 2.0
sigma = 6 * F_plug * h_plug / (b_stop * t_stop ** 2)
check(sigma <= 10.0, f"headphone plug push ({F_plug:.0f} N, ASSUMED) on the frame's tab behind "
      f"the jack: {sigma:.1f} MPa bending at its root (limit 10 MPa across printed layers, "
      "ASSUMED)")
area = math.pi * C.DOT_A ** 2
print(f"  one dome (base {2 * C.DOT_A:.1f} mm) shears off at {area * 10:.0f}-{area * 20:.0f} N; "
      "a fingernail flick is ASSUMED at 5-20 N -> test on the first print")
perim = 2 * (C.KEY_W + C.KEY_H)
print(f"  key flange: ~{perim * flange * 20 * 0.5:.0f} N before it shears (top/bottom edges only)")
print("  6x6 tact switch stop strength 3 kgf ~29 N for 15 s (DS); a fingertip press is "
      "ASSUMED 2-15 N")
warn("side volume switches: a hard push goes straight into the switch, and I found no "
     "end-stop strength for the 3.5 x 6 mm right-angle type -> push-test the first board")

# ---------------------------------------------------------------- 5 life
head("5. SWITCH LIFE")
PAT = C.PAT
dig_pats = [PAT[c] for c in "abcdefghij"]
chars = [PAT[c] for c in PAT] + dig_pats + [C.NUM_SIGN]   # digits as their a-j pattern alone
# (option b, agreed Dec 2026), plus "make the number sign" as one more practice item
per_char = {d: sum(str(d) in p for p in chars) / len(chars) for d in range(1, 7)}
presses = {d: 2 * v * 1.3 for d, v in per_char.items()}   # raise + lower, +30% corrections ASSUMED
worst = max(presses, key=presses.get)
for per_day in (30, 60):
    days = 10000 / (presses[worst] * per_day)
    warn(f"practice dot {worst}: {presses[worst]:.1f} presses per character, {per_day} "
         f"characters/day (ASSUMED) -> a 10,000-cycle switch (DS) lasts ~{days:.0f} school days")
print("  -> no long-life latching switch fits: C&K PVB6 EE (>= 100,000 cycles, DS) is 12.5 mm "
      "tall. Mitigation: 6 spare switches per board; the practice board is small and separate.")
print("  key switches (6x6, 260 gf): 60,000-500,000 cycles (DS) -> years at 50 presses/day")

# ---------------------------------------------------------------- 6 power
head("6. BATTERY LIFE (Pico DS: 0.8 mA dormant; DFPlayer DS: 20 mA standby; PAM8302A DS: 4 mA "
     "quiescent; rest ASSUMED)")
cap_mAh = 1000 * 0.8                      # usable share ASSUMED
pico_awake, dfp_idle, amp_idle, play_extra = 12.0, 20.0, 4.0, 130.0
for duty in (0.15, 0.30):
    avg = pico_awake + dfp_idle + amp_idle + duty * play_extra
    print(f"  in use, speaking {duty:.0%} of the time: {avg:.0f} mA -> {cap_mAh / avg:.1f} h")
sleep = 0.8 + 0.02          # DFPlayer and amplifier share one rail, switched off in sleep
check(cap_mAh / sleep / 24 > 30, f"asleep (DFPlayer powered off): {sleep:.2f} mA -> "
      f"{cap_mAh / sleep / 24:.0f} days")
print("  without cutting the DFPlayer's power in sleep: "
      f"{cap_mAh / (0.8 + dfp_idle) / 24:.1f} days -> the DFPlayer power switch is required")
print("  charging: the cell spec allows 0.5 C max (DS) -> set the TP4056 module to 0.5 A "
      "(RPROG 2.4 kohm), charge only at 0-45 C (DS)")

# ---------------------------------------------------------------- 7 pins
head("7. MICROCONTROLLER PINS (Raspberry Pi Pico: 26 GPIO, 3 of them ADC)")
matrix_inputs = 36 + 1 + 2        # keys + CHECK + 2 volume, scanned with diodes
rows, cols = 6, 7
need = {"key matrix 6 x 7 (39 of 42 positions)": rows + cols, "practice dots (direct)": 6,
        "mode + set sliders (resistor ladder, 1 ADC)": 1, "DFPlayer TX": 1, "DFPlayer BUSY": 1,
        "DFPlayer + amplifier power switch": 1, "charger CHRG status": 1,
    "headphone plug detect (caps the volume)": 1}
check(rows * cols >= matrix_inputs, f"matrix has {rows * cols} positions for {matrix_inputs} buttons")
total = sum(need.values())
for k, v in need.items():
    print(f"  {v:2d}  {k}")
check(total <= 26, f"{total} GPIO used of 26 (battery voltage uses the Pico's internal VSYS/3 "
      "input, no pin)")
print("  power slider switches a P-MOSFET gate (the slide switch is rated 0.3 A, DS), not the "
      "battery current")
print("  the speaker mute needs no pin: the jack's own contact cuts the amplifier's input")
warn("headphone level is not measured: series resistors in the headphone lines plus a firmware "
     "volume cap; children's headphones are commonly limited to 85 dB -> measure on the first board")

# ---------------------------------------------------------------- 8 Braille + logic
head("8. BRAILLE TABLE AND PRACTICE LOGIC")
sets = {k: frozenset(v) for k, v in PAT.items()}
check(len(set(sets.values())) == 26, "26 different letter patterns")
check(frozenset(C.NUM_SIGN) not in sets.values(), "number sign is not a letter")
mirror = str.maketrans("123456", "456123")
pairs = sorted({tuple(sorted((k, k2))) for k, v in PAT.items() for k2, v2 in sets.items()
                if v2 == frozenset(v.translate(mirror)) and k != k2})
print(f"  mirror pairs needing a special hint: {', '.join(a + '/' + b for a, b in pairs)}")
REV = {v: k for k, v in sets.items()}
ok = True
longest = 0
for target in PAT:
    want = sets[target]
    for n in range(1, 64):
        formed = frozenset(str(i) for i in range(1, 7) if n >> (i - 1) & 1)
        if formed == want:
            continue
        diff = len(want - formed) + len(formed - want)
        hints = 2 if diff <= 2 else 0          # rule: at most 2 corrections, else restate
        longest = max(longest, hints)
        fixed = set(formed) | set(want - formed) if diff <= 2 else set(want)
        fixed -= (formed - want) if diff <= 2 else set()
        ok &= frozenset(fixed) == want
check(ok, "the 2-correction rule always ends at the target (26 patterns x 63 answers; the "
      "10 digits reuse the a-j patterns). This checks the rule, not firmware: none exists yet")
check(longest <= 2, "no spoken reply has more than 2 corrections")
print("  digits are practised as the a-j pattern alone (the board asked for a digit); in digits "
      "mode the board sometimes asks for the number sign itself")
logo_cells = [PAT[ch] for ch in C.LOGO_BRAILLE]
check(all(logo_cells), f"logo Braille \"{C.LOGO_BRAILLE}\" uses only the 26 letters the board "
      "teaches (uncontracted, no capital sign)")
check(C.LOGO_H < C.MARK_H < C.DOT_H, f"logo raised {C.LOGO_H} mm: lower than the working marks "
      f"({C.MARK_H}) and the dots ({C.DOT_H}), so it stays quiet under the fingers")
check(6.0 <= C.BRAILLE_CELL <= 7.6, f"logo Braille cell spacing {C.BRAILLE_CELL} mm (standard "
      "range about 6.0-7.6)")

# ---------------------------------------------------------------- 9 layout
head("9. LAYOUT AND SIZE")
sx = C.sign_centres()
for (_, kx, _), (nx, _) in zip(C.digit_keys(), sx):
    own = (kx - C.DOT_S / 2) - (nx + C.DOT_S / 2)
gap_prev = (sx[1][0] - C.DOT_S / 2) - (C.digit_keys()[0][1] + C.DOT_S / 2)
check(own < gap_prev, f"each number sign is {own:.1f} mm from its own key's dots and "
      f"{gap_prev:.1f} mm from the key before it")
print(f"  board {C.BOARD_W} x {C.BOARD_H} x {C.CASE_TOP} mm")

# ---------------------------------------------------------------- 10 print files
head("10. PRINT FILES (reads ../cad/out: clash report, part sizes, support-free check)")
import json  # noqa: E402
import struct  # noqa: E402

OUTD = os.path.join(HERE, "..", "cad", "out")
try:
    clash = json.load(open(os.path.join(OUTD, "clash_report.json")))
    parts = json.load(open(os.path.join(OUTD, "parts.json")))
except FileNotFoundError:
    clash, parts = None, None
    warn("CAD outputs not found: run cad/sparsh_cad.py first")
if clash is not None:
    check(not clash["at_rest"], f"no overlapping parts at rest ({len(clash['at_rest'])} found)")
    check(not clash["moving"], "no collisions while keys/caps are pressed and sliders moved "
          f"({len(clash['moving'])} found)")
if parts:
    big = max(max(p["size_mm"][0], p["size_mm"][1]) for p in parts.values())
    for name, b in (("180 x 180", 180), ("220 x 220", 220), ("256 x 256", 256)):
        print(f"  {name} bed: largest part {big:.0f} mm -> fits = {big <= b}")
    check(big <= 180, f"every part fits a 180 x 180 mm bed (largest {big:.0f} mm)")


def stl_tris(path):
    with open(path, "rb") as f:
        f.read(80)
        n = struct.unpack("<I", f.read(4))[0]
        data = f.read(n * 50)
    return [struct.unpack_from("<12f", data, i * 50) for i in range(n)]


def support_report(path, cell=0.25):
    """Down-facing faces above the bed (steeper than 45 deg). Each flat level is drawn on a
    0.25 mm grid; the widest unsupported span = 2 x the largest distance from any patch cell
    to the patch edge (a 1.2 mm ledge ring scores 1.2, a 40 mm bridge scores 40)."""
    from collections import deque
    tris = stl_tris(path)
    zmin = min(min(t[5], t[8], t[11]) for t in tris)
    levels = {}
    for t in tris:
        if t[2] < -0.7 and min(t[5], t[8], t[11]) > zmin + 0.15:
            levels.setdefault(round(t[5], 1), []).append(t)
    n_down = sum(len(v) for v in levels.values())
    worst = 0.0
    for tl in levels.values():
        x0 = min(min(t[3], t[6], t[9]) for t in tl) - cell
        y0 = min(min(t[4], t[7], t[10]) for t in tl) - cell
        x1 = max(max(t[3], t[6], t[9]) for t in tl) + cell
        y1 = max(max(t[4], t[7], t[10]) for t in tl) + cell
        nx, ny = int((x1 - x0) / cell) + 2, int((y1 - y0) / cell) + 2
        grid = bytearray(nx * ny)
        for t in tl:
            ax, ay, bx_, by_, cx_, cy_ = t[3], t[4], t[6], t[7], t[9], t[10]
            den = (by_ - cy_) * (ax - cx_) + (cx_ - bx_) * (ay - cy_)
            if abs(den) < 1e-12:
                continue
            i0, i1 = int((min(ax, bx_, cx_) - x0) / cell), int((max(ax, bx_, cx_) - x0) / cell) + 1
            j0, j1 = int((min(ay, by_, cy_) - y0) / cell), int((max(ay, by_, cy_) - y0) / cell) + 1
            for j in range(j0, j1 + 1):
                py = y0 + (j + 0.5) * cell
                for i in range(i0, i1 + 1):
                    px = x0 + (i + 0.5) * cell
                    w0 = ((by_ - cy_) * (px - cx_) + (cx_ - bx_) * (py - cy_)) / den
                    w1 = ((cy_ - ay) * (px - cx_) + (ax - cx_) * (py - cy_)) / den
                    if w0 >= -1e-6 and w1 >= -1e-6 and w0 + w1 <= 1 + 1e-6:
                        grid[j * nx + i] = 1
        dist = [-1] * (nx * ny)
        q = deque()
        for k in range(nx * ny):
            if not grid[k]:
                dist[k] = 0
                q.append(k)
        while q:
            k = q.popleft()
            i, j = k % nx, k // nx
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ii, jj = i + di, j + dj
                if 0 <= ii < nx and 0 <= jj < ny:
                    kk = jj * nx + ii
                    if dist[kk] < 0:
                        dist[kk] = dist[k] + 1
                        q.append(kk)
        worst = max(worst, 2 * (max(dist) - 0.5) * cell)
    return n_down, max(worst, 0.0)


if parts:
    stl_dir = os.path.join(OUTD, "stl")
    for name in sorted(parts):
        path = os.path.join(stl_dir, name + ".stl")
        if not os.path.exists(path) or (name.startswith("key_") and name not in ("key_a", "key_q")):
            continue
        n, span = support_report(path)
        check(span <= 12.0, f"{name:<20} no supports needed (widest bridge {span:.1f} mm, "
              f"{n} down-facing triangles)")
one = os.path.join(OUTD, "onepiece", "parts.json")
if os.path.exists(one):
    p1 = json.load(open(one))
    bx = max(p["size_mm"][0] for p in p1.values())
    by_ = max(p["size_mm"][1] for p in p1.values())
    print(f"  one-piece set (cad/out/onepiece): largest {bx:.0f} x {by_:.0f} mm -> needs a bed "
          f"of about {bx + 3:.0f} x {by_ + 4:.0f} mm or more")
    for name in sorted(p1):
        n, span = support_report(os.path.join(OUTD, "onepiece", "stl", name + ".stl"))
        check(span <= 12.0, f"onepiece/{name:<11} no supports needed (widest bridge {span:.1f} mm)")

print("\n" + ("ALL HARD CHECKS PASSED" if not FAILS else f"{len(FAILS)} CHECK(S) FAILED")
      + f", {len(WARNS)} warning(s)")
sys.exit(1 if FAILS else 0)
