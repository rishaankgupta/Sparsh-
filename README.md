# Sparsh

A talking Braille practice board for blind and low-vision children. It works fully
offline: a child presses a key and hears its name, or forms a letter in the practice
cell and is told what to fix. It covers the 26 English letters and the 10 digits.

This repository holds the design: parametric CAD for every 3D-printed part, the exported
print files, a design review with stress tests, and the earlier concept images.

**Status: design v1.1, not yet printed or tested.** Several sizes are placeholders until
the real switches, modules and battery are measured (see "Still to measure" below).

![Assembled board](cad/out/preview/cad_assembled.png)

## What's where

| Folder | Contents |
|---|---|
| `cad/sparsh_cad.py` | Parametric CAD source (CadQuery). Every size is a named constant at the top. |
| `cad/out/stl/` | Print files, already in print orientation. |
| `cad/out/step/` | The same parts as STEP for editing in Fusion, FreeCAD or Onshape, plus `ASSEMBLY_sparsh.step` with every part in place. |
| `cad/out/ref/` | Placeholder blocks for the bought parts (boards, switches, modules). For checking and pictures only, not for printing. |
| `cad/out/preview/` | Assembled and exploded views, cross-sections, the printed-parts sheet, and two guides: `guide_controls.png` (outside) and `guide_inside.png` (inside). |
| `cad/out/parts.json` | Per-part quantity, size and solid volume. `clash_report.json` lists part overlaps (currently none). |
| `review/DESIGN_REVIEW.md` | Harsh design review: what would have failed, what changed and why. |
| `review/stress_tests.py` | The numbers behind the review: thickness, flex, dot strength, battery life, practice logic. |
| `concept/` | Earlier concept images and key-piece photos. Where they differ from the CAD, the CAD wins (see the end of this file). |

## The board in numbers

- **Size:** 277 x 161 mm, 12.5 mm thick. The tops of the key dots are at 14.2 mm, and a
  raised practice dot is at 14.0 mm.
- **Learning keys:** 36 keys, 12 x 14 mm, with real-size Braille domes (1.5 mm wide,
  0.7 mm tall, 2.4 mm apart). A cut corner marks dot 1, so a key only fits one way.
  - Each key sits on a momentary 6 x 6 mm tactile switch (260 gf).
  - Digit keys are the a-j pieces.
- **Number signs:** printed as part of the bottom case. A 4.6 x 8.4 mm pillar rises from
  the case floor, through a cut-out in the digits circuit board and a hole in the top
  plate. The sign (dots 3-4-5-6) is printed on its top, flush with the board surface,
  just left of each digit key. Nothing moves, and there are no separate pieces.
- **Practice cell:** 6 jumbo dots, 11 mm across and 18 mm apart, on latching 5.8 mm
  switches. A dot is flush when pressed down and stands up when released.
- **CHECK:** a 20 mm dished button.
- **Sliders (top row):** power, mode and practice set. Each has a captive printed cap
  (it can't be pulled off) on an SS12D00-type slide switch.
- **Power:** a new BIS-registered LiPo pouch cell (about 5 x 40 x 60 mm), in its own bay
  under a rigid cover. It charges over USB-C (back edge). There's also a 3.5 mm
  headphone jack (back edge) and a volume wheel (right edge).
- **Material:** PETG for every final part (PLA softens at 55-60 °C).

## Controls and how a child uses them

See `cad/out/preview/guide_controls.png`.

| Control | Where | How it's used |
|---|---|---|
| Power slider | top row, left, inside a groove ring | Right = ON (one dot marks it); the board says "Sparsh on". Left = OFF. |
| Mode slider | top row, middle | Left = Learn (1 dot). Right = Practice (2 dots). The board says the mode. |
| Practice-set slider | top row, right | Left = mixed (1 dot), middle = letters only (2 dots), right = digits only (3 dots). |
| Volume wheel | right edge | Roll its edge with a thumb. It sticks out 0.8 mm. |
| CHECK | right of the practice cell | Practice: press when the letter is done. Empty cell: repeats the question. Hold 2 s: skips it. Learn: repeats the last key. |
| Practice cell | right side | Press a dot once: it pops up and becomes part of the letter. Press again: it goes down. |
| Letter and digit keys | left side | Press: the board says the letter or digit. The key springs back. |
| USB-C port | back edge | Charge with a normal phone charger. |
| Headphone jack | back edge | Plug in headphones and the speaker goes quiet. |

Each slider position is 2 mm from the next (switch datasheet). A child can tell the
position by feeling which end of the slot is empty, and by the dots next to the slot.

## Printing

Printer: any FDM printer. With the default `SPLIT = True`, the biggest parts are
154 x 157 mm (top plate, left) and 140 x 161 mm (case, left), so a 180 x 180 mm bed is
enough. If your bed is at least 280 x 165 mm, set `SPLIT = False` in `cad/sparsh_cad.py`
and re-run to get a one-piece plate and case.

| Part | Qty | Orientation | Notes |
|---|---|---|---|
| `key_a` ... `key_j` | 2 each | top up | the second set are the digit keys 1-9, 0 |
| `key_k` ... `key_z` | 1 each | top up | |
| `practice_cap` | 6 | top up | |
| `check_cap` | 1 | top up | |
| `slider_cap` | 3 | flange down | power, mode, practice set |
| `top_plate_left`, `top_plate_right` | 1 each | as exported (touch side on the bed) | smooth bed gives the best touch surface |
| `shell_left`, `shell_right` | 1 each | floor down | the 10 number signs are on these; print the top 1.5 mm at 0.08-0.12 mm layers |
| `battery_cover` | 1 | flat | |
| `splice_bar` | 2 | flat | joins the shell halves (split version only) |

Suggested settings (starting points, not tested):
- Keys and caps: 0.08-0.12 mm layers, 100% infill, 0.4 mm nozzle.
- Plates and shell: 0.2 mm layers, 4 walls, 25-30% infill. For the shell, use the
  slicer's variable layer height (or a height-range modifier) to print the top 1.5 mm
  at 0.08-0.12 mm, so the number-sign dots come out round.
- The solid volume of all parts is about 350 g of PETG. Real use is lower with infill.

**First test print, before anything else:** print `key_b` and `key_q`, plus a small test
piece of the shell with one number sign (in the slicer, cut `shell_left` to the area
around x = 30-43 mm, y = 6-24 mm). Let a Braille reader feel them, and try to pick a dome
off with a fingernail (review item M7). If the domes fail, set `DOTS = "balls"` and use
1.5 mm stainless steel balls set in glue.

## Assembly (outline)

See `cad/out/preview/guide_inside.png` for where each part sits.

1. Lay the top plate halves face down.
2. Drop each key into its hole from the back (the cut corner shows which way it goes),
   then the 6 practice caps, the CHECK cap and the 3 slider caps.
3. Lay the four circuit boards on the plate's ribs: letters, digits, practice + CHECK,
   and the controls board. Each slide-switch lever goes into the socket under its cap.
4. In the bottom case: fit the battery in its bay with a foam pad and screw on the battery
   cover; put the speaker in its cup; stick the charger module in its holder with foam
   tape (USB-C against the back wall); drop the headphone jack onto its rails; fit the
   volume pot in its holder.
5. Lower the bottom case onto the stack. The 10 number-sign pillars go up through the
   digits board's cut-outs and the top plate's holes. Fix it from below with M2 x 10
   self-tapping screws into the plate's towers. Put rubber feet in the four recesses.

## Bought parts (prices not checked yet)

- 36 x 6 x 6 mm tactile switches, 4.3 mm tall, 260 gf, through-hole (the keys), plus
  1 x 6 x 6 mm tactile switch 7.3 mm tall (CHECK).
- 6 x 5.8 mm self-locking (latching) push switches (practice dots).
- Slide switches: 2 x SS12D00 (2-position, power and mode) and 1 x SS13D07 (3-position,
  practice set), with a 2 mm lever ("G2"). If you can only get a 3 or 4 mm lever, cut it
  down to 2 mm. These switches are rated about 0.2-0.5 A in listings, so the power slider
  should switch a small MOSFET, not the full battery current.
- 4 circuit boards: letters, digits (with 10 cut-outs for the sign pillars), practice +
  CHECK, and controls (to be designed).
- Microcontroller board (up to about 35 x 18 mm, under 4.5 mm tall), DFPlayer Mini
  (20 x 20 mm), microSD card, 30 mm speaker about 5 mm thick (4 or 8 ohm).
- TP4056-type USB-C charger module with protection (about 28 x 17 mm), with its TEMP pin
  wired to an NTC on the cell (most modules ship with temperature sensing turned off).
- LiPo pouch cell about 5 x 40 x 60 mm with a protection board, BIS-registered.
- B103 (10 kOhm) dial potentiometer with a 16 mm wheel (volume), PJ-320A 3.5 mm jack.
- About 30 M2 x 10 self-tapping screws, 4 x 10 mm rubber feet, double-sided foam tape.

## Still to measure (placeholders in the CAD)

| Constant in `sparsh_cad.py` | Assumed | Why it matters |
|---|---|---|
| `LATCH_DROP`, `LATCH_STEM`, `LATCH_BODY_H`, `LATCH_STROKE` | 1.5, 2.4 x 2.4, 6.2, 3.0 mm | practice cap height and socket |
| `TACT_H`, `TACT_ACT_D` | 4.3, 3.5 mm | key height and socket |
| `SLIDE_FRAME`, `SLIDE_LEVER` | 8.6 x 3.6 x 3.5, 2.0 x 1.5 x 2.0 mm | slider cap socket and height |
| `VOL_BODY`, `VOL_WHEEL` | 13 x 3.5, 16 x 2.5 mm | volume holder (rough until measured) |
| `CHG`, `JACK` | 28 x 17 x 1.0 + 3.2, 14.1 x 5 x 6 mm | charger and jack holders, port heights |
| `MCU_ZONE`, `DFP_ZONE` | 35 x 18.5 x 4.5, 20 x 20 x 4 mm | room on the controls board |
| `BAT` | 65 x 40 x 5 mm | battery bay size |
| `SPK_D`, `SPK_T` | 30, 5 mm | speaker cup |

After measuring, change the constant and run:

```
pip install cadquery==2.8.0 matplotlib
python cad/sparsh_cad.py      # rebuilds STL, STEP, clash check, sections
python cad/render_cad.py      # rebuilds the preview images
```

## Firmware rules from the review

- Speak on every key press that lasts at least 80 ms. Speak the most recent key only.
- Practice: never give more than 2 corrections. Give a mirror hint for d/f, e/i, h/j and
  r/w. Holding CHECK for 2 s skips the question. After 20 s, say which dots are still up.
- Auto power-off (sleep) after 5 minutes idle; CHECK wakes it. Spoken low-battery warning.
- Speak every switch change, for example "Practice. Letters only."

## What changed from the concept images

The concept images in `concept/` came first. The CAD replaces them where they differ:
- The learning keys are momentary, not push-on/push-off, so the board fits in 12.5 mm.
- The board is 277 x 161 mm instead of 290 x 180 mm.
- The number sign is part of the bottom case, flush with the surface. It sits 7.4 mm from
  its own key's dots and 12.8 mm from the key before it.
- The three sliders are in the top row; the volume wheel is in the right edge.
