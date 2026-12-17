#!/usr/bin/env python3
"""
Sparsh design stress tests (numbers behind DESIGN_REVIEW.md).

Every input is marked SOURCED (from a datasheet or listing, see the review),
ASSUMED (my estimate, must be measured) or CHOSEN (a design decision).
Run: python stress_tests.py
"""
import itertools

print("=" * 78)
print("1. THICKNESS STACK-UP (mm, from the case floor's underside)")
print("=" * 78)
FLOOR = 1.6          # CHOSEN: 8 layers at 0.2 mm
PIN_GAP = 1.6        # ASSUMED: room for trimmed through-hole pins under the PCB
PCB = 1.6            # SOURCED: standard FR4 thickness
PLATE = 2.0          # CHOSEN: top plate
FLANGE = 0.8         # CHOSEN: key flange under the plate
KEY_UP = 1.0         # CHOSEN: key top above the plate (fixed keys)
DOME = 0.7           # CHOSEN: dome height


def stack(name, switch_h, latching, latch_drop=1.5):
    pcb_top = FLOOR + PIN_GAP + PCB
    act = pcb_top + switch_h                    # actuator / stem top, at rest
    if latching:
        # key top flush with the plate when latched, so the plate top is set by
        # the latched stem + a 1.6 mm key top face
        plate_top = act - latch_drop + 1.6
    else:
        plate_top = act + FLANGE + PLATE        # flange rests on the actuator
    tallest = plate_top + (latch_drop if latching else KEY_UP) + DOME
    ok = "fits" if plate_top <= 15.0 else "TOO THICK"
    print(f"{name:<46} case {plate_top:5.1f} mm, with keys {tallest:5.1f} mm  -> {ok}")
    return plate_top


# switch heights: SOURCED from listings / datasheets (body + stem, excluding pins)
stack("8.5 mm self-locking (13.5 mm tall), latching", 13.5, True)
stack("5.8 mm self-locking (9.5 mm tall), latching", 9.5, True)
stack("6x6 tactile, 4.3 mm tall, momentary", 4.3, False)
stack("6x6 tactile, 5.0 mm tall, momentary", 5.0, False)

print("\nPractice cell: 5.8 mm self-locking switch on a small PCB that sits in a")
print("1.0 mm floor pocket (no pin gap). Cap thickness needed so a latched dot is flush:")
ZP = 12.5            # CHOSEN: plate top for the final design
for d in (1.0, 1.5, 2.0):           # ASSUMED latch drop range: measure the real part
    stem_top = (FLOOR - 1.0) + PCB + 9.5
    cap = ZP - (stem_top - d)
    print(f"  latch drop {d:.1f}: stem top {stem_top:.1f}, cap above stem {cap:.1f} mm, "
          f"raised dot stands {d:.1f} mm")

print("\n" + "=" * 78)
print("2. FLEX UNDER A CHILD'S HAND (simply supported strip, centre load)")
print("   Pessimistic: real plates spread load sideways. Measure on a printed sample.")
print("=" * 78)
E_PETG = 1500.0      # ASSUMED: printed PETG modulus, MPa (bulk ~2000)
E_FR4 = 20000.0      # ASSUMED: FR4 modulus, MPa
for label, E, t, b in (("top plate PETG 2.0 mm", E_PETG, 2.0, 20),
                       ("top plate PETG 2.5 mm", E_PETG, 2.5, 20),
                       ("PCB FR4 1.6 mm", E_FR4, 1.6, 20)):
    I = b * t ** 3 / 12
    row = []
    for L in (25, 38, 60):
        for F in (20, 50):          # ASSUMED: 20 N firm finger, 50 N leaning hand
            row.append(f"L={L} F={F}: {F * L ** 3 / (48 * E * I):5.2f}")
    print(f"{label:<24}" + " | ".join(row))

print("\n" + "=" * 78)
print("3. PRINTED DOME STRENGTH (dome sheared off at its base)")
print("=" * 78)
import math  # noqa: E402
area = math.pi * 0.75 ** 2
for tau in (10, 20):                # ASSUMED: printed PETG shear strength, MPa
    print(f"  base area {area:.2f} mm^2 x {tau} MPa = {area * tau:.0f} N to shear a dome off")
print("  A fingernail flick is ASSUMED at 5-20 N, so a weak print can lose dots.")
perim = 2 * (12 + 14) - (4 - math.pi) * 1.8 * 3 / 2 - (2 - math.sqrt(2)) * 2.5
flange_t = 0.8       # CHOSEN
tau = 20             # ASSUMED: printed PETG shear strength, MPa
print(f"  key flange: perimeter {perim:.0f} mm x {flange_t} mm x {tau} MPa = "
      f"{perim * flange_t * tau:.0f} N before the flange shears off")

print("\n" + "=" * 78)
print("4. BATTERY LIFE (all currents ASSUMED except DFPlayer standby)")
print("=" * 78)
mcu = 25.0           # ASSUMED: microcontroller awake, mA
dfp_idle = 20.0      # SOURCED: DFPlayer standby current (AZ-Delivery manual)
dfp_play = 150.0     # ASSUMED: playing speech at a classroom volume, mA
for cap in (1000, 1500):
    for duty in (0.15, 0.30):       # ASSUMED: share of time the board is speaking
        avg = mcu + dfp_idle + duty * (dfp_play - dfp_idle)
        print(f"  {cap} mAh, speaking {duty:.0%} of the time: about {avg:.0f} mA "
              f"-> {0.8 * cap / avg:.0f} h (80% usable)")
print("  Without auto power-off, a board left on in a bag drains in about a day.")

print("\n" + "=" * 78)
print("5. BRAILLE TABLE CHECKS")
print("=" * 78)
PAT = {"a": "1", "b": "12", "c": "14", "d": "145", "e": "15", "f": "124", "g": "1245",
       "h": "125", "i": "24", "j": "245", "k": "13", "l": "123", "m": "134", "n": "1345",
       "o": "135", "p": "1234", "q": "12345", "r": "1235", "s": "234", "t": "2345",
       "u": "136", "v": "1236", "w": "2456", "x": "1346", "y": "13456", "z": "1356"}
NUM, CAP = "3456", "6"
sets = {k: frozenset(v) for k, v in PAT.items()}
assert len(set(sets.values())) == 26, "two letters share a pattern"
assert frozenset(NUM) not in sets.values() and frozenset(CAP) not in sets.values()
print("  26 unique letter patterns; number sign and capital sign are not letters: OK")

# mirror risk: patterns a child might form mirrored (left/right columns swapped)
mirror = str.maketrans("123456", "456123")
pairs = []
for k, v in PAT.items():
    m = frozenset(v.translate(mirror))
    for k2, v2 in sets.items():
        if v2 == m and k < k2:
            pairs.append(f"{k}<->{k2}")
print(f"  mirror-image pairs (easy to confuse): {', '.join(pairs)}")

print("\n" + "=" * 78)
print("6. PRACTICE MODE: every target x every possible answer (36 x 63)")
print("=" * 78)
REV = {v: k for k, v in sets.items()}
POS = {1: "top left", 2: "middle left", 3: "bottom left",
       4: "top right", 5: "middle right", 6: "bottom right"}


def respond(target, formed):
    want = sets[target]
    if formed == want:
        return ["correct", target]
    out = ["you made", REV[formed]] if formed in REV else ["not a letter"]
    out += [f"raise {d}" for d in sorted(want - formed)]
    out += [f"lower {d}" for d in sorted(formed - want)]
    return out + ["try again"]


clips = set()
checked = 0
for target in PAT:
    for n in range(1, 64):
        formed = frozenset(str(i) for i in range(1, 7) if n >> (i - 1) & 1)
        r = respond(target, formed)
        # the hints must turn the answer into the target exactly
        fixed = set(formed)
        for c in r:
            if c.startswith("raise "):
                fixed.add(c[-1])
            if c.startswith("lower "):
                fixed.discard(c[-1])
        assert frozenset(fixed) == sets[target]
        clips.update(c for c in r if not c in PAT)
        checked += 1
print(f"  {checked} answer/target pairs checked: every hint list fixes the answer: OK")
names = 26 + 10 + 1
per_lang = names + 36 + 36 + len(clips) + 6 + 12
print(f"  clips per language (estimate): {names} names + 36 'make X' + 36 'correct X' + "
      f"{len(clips)} hint/feedback parts + 6 position names + 12 mode/status = {per_lang}")
worst = max((respond(t, frozenset(str(i) for i in range(1, 7) if n >> (i - 1) & 1))
             for t in PAT for n in range(1, 64)), key=len)
print(f"  longest spoken reply has {len(worst)} parts, e.g. {worst}")

print("\n" + "=" * 78)
print("7. FOOTPRINT WITH 8 mm PADDING (old layout coordinates, mm)")
print("=" * 78)
elems = {"a key left edge": 18.0, "CHECK right edge": 279.0,
         "digit keys bottom edge": 20.0, "speaker top edge": 165.0}
x0, x1 = elems["a key left edge"] - 8, elems["CHECK right edge"] + 8
y0, y1 = elems["digit keys bottom edge"] - 8, elems["speaker top edge"] + 8
print(f"  old board 290 x 180 mm -> new board {x1 - x0:.0f} x {y1 - y0:.0f} mm")
