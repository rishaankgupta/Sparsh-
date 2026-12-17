# Sparsh

A talking Braille practice board for blind and low-vision children. It works fully
offline: a child presses a key and hears its name, or forms a letter in the practice
cell and is told what to fix. It covers the 26 English letters and the 10 digits.

This repository holds the design: parametric CAD for every 3D-printed part, the exported
print files, a design review with stress tests, and the earlier concept images.

**Status: design v1, not yet printed or tested.** Several sizes are placeholders until
the real switches and battery are measured (see "Still to measure" below).

![Assembled board](cad/out/preview/cad_assembled.png)

## What's where

| Folder | Contents |
|---|---|
| `cad/sparsh_cad.py` | Parametric CAD source (CadQuery). Every size is a named constant at the top. |
| `cad/out/stl/` | Print files, already in print orientation. |
| `cad/out/step/` | The same parts as STEP for editing in Fusion, FreeCAD or Onshape, plus `ASSEMBLY_sparsh.step` with every part in place. |
| `cad/out/preview/` | Assembled view, exploded view, cross-sections and the printed-parts sheet. |
| `cad/out/parts.json` | Per-part quantity, size and solid volume. `clash_report.json` lists part overlaps (currently none). |
| `review/DESIGN_REVIEW.md` | Harsh design review: what would have failed, what changed and why. |
| `review/stress_tests.py` | The numbers behind the review: thickness, flex, dot strength, battery life, practice logic. |
| `concept/` | Earlier concept images and key-piece photos. Where they differ from the CAD, the CAD wins (see below). |

## The board in numbers

- **Size:** 277 x 161 mm, 12.5 mm thick. The tops of the key dots are at 14.2 mm, and a
  raised practice dot is at 14.0 mm.
- **Learning keys:** 36 keys, 12 x 14 mm, with real-size Braille domes (1.5 mm wide,
  0.7 mm tall, 2.4 mm apart). A cut corner marks dot 1, so a key only fits one way.
  - Each key sits on a momentary 6 x 6 mm tactile switch (260 gf).
  - Digit keys are the a-j pieces. A number-sign tile (dots 3-4-5-6) sits in the board
    just left of each digit key.
- **Practice cell:** 6 jumbo dots, 11 mm across and 18 mm apart, on latching 5.8 mm
  switches. A dot is flush when pressed down and stands up when released.
- **CHECK:** a 20 mm dished button.
- **Power:** a new BIS-registered LiPo pouch cell (about 5 x 40 x 60 mm), in its own bay
  under a rigid cover. It charges over USB-C, and there's a 3.5 mm headphone jack.
- **Material:** PETG for every final part (PLA softens at 55-60 °C).

## Printing

Printer: any FDM printer. With the default `SPLIT = True`, the biggest part is
157 x 161 mm. If your bed is at least 280 x 165 mm, set `SPLIT = False` in
`cad/sparsh_cad.py` and re-run to get one-piece plate and shell.

| Part | Qty | Orientation | Notes |
|---|---|---|---|
| `key_a` ... `key_j` | 2 each | top up | the second set are the digit keys 1-9, 0 |
| `key_k` ... `key_z` | 1 each | top up | |
| `number_sign_tile` | 10 | top up | |
| `practice_cap` | 6 | top up | |
| `check_cap` | 1 | top up | |
| `top_plate_left`, `top_plate_right` | 1 each | as exported (touch side on the bed) | smooth bed gives the best touch surface |
| `shell_left`, `shell_right` | 1 each | floor down | |
| `battery_cover` | 1 | flat | |
| `splice_bar` | 2 | flat | joins the shell halves (split version only) |
| `slide_knob` | 2 | top up | fits the slide-switch levers (lever size assumed) |

Suggested settings (starting points, not tested):
- Keys, tiles and caps: 0.08-0.12 mm layers, 100% infill, 0.4 mm nozzle.
- Plates and shell: 0.2 mm layers, 4 walls, 25-30% infill.
- The solid volume of all parts is about 340 g of PETG. Real use is lower with infill.

**First test print, before anything else:** print `key_b`, `key_q` and one
`number_sign_tile`. Let a Braille reader feel them, and try to pick a dome off with a
fingernail (review item M7). If the domes fail, set `DOTS = "balls"` and use 1.5 mm
stainless steel balls set in glue.

## Assembly (outline)

1. Lay the top plate halves face down.
2. Drop each key into its hole from the back. The cut corner shows which way it goes.
   Then drop in the 10 number-sign tiles, the 6 practice caps and the CHECK cap.
3. Lay the three PCBs (letters, digits, practice + CHECK) on the plate's ribs, with the
   switches under the keys.
4. Fit the battery in its bay with a foam pad, and screw on the battery cover. Fit the
   speaker in its cup, the modules, and the edge parts (USB-C, jack, power switch,
   volume wheel).
5. Put the shell over everything, and fix it from below with M2 x 10 self-tapping
   screws into the plate's towers. Put rubber feet in the four recesses.

## Bought parts (prices not checked yet)

- 36 x 6 x 6 mm tactile switches, 4.3 mm tall, 260 gf, through-hole (the keys), plus
  1 x 6 x 6 mm tactile switch 7.3 mm tall (CHECK).
- 6 x 5.8 mm self-locking (latching) push switches (practice dots).
- 3 PCBs: letters, digits, and practice + CHECK (to be designed).
- Microcontroller board, DFPlayer Mini, microSD card, 30 mm speaker about 5 mm thick
  (4 or 8 ohm).
- LiPo pouch cell about 5 x 40 x 60 mm with a protection board, BIS-registered.
  Plus a USB-C charger module with temperature cut-off (an NTC on the cell).
- Side-actuated slide switch (power), 2 slide switches (mode, practice set), thumb-wheel
  potentiometer (volume), 3.5 mm jack.
- About 25 M2 x 10 self-tapping screws, 4 x 10 mm rubber feet.

## Still to measure (placeholders in the CAD)

| Constant in `sparsh_cad.py` | Assumed | Why it matters |
|---|---|---|
| `LATCH_DROP`, `LATCH_STEM`, `LATCH_BODY_H`, `LATCH_STROKE` | 1.5, 2.4 x 2.4, 6.2, 3.0 mm | practice cap height and socket |
| `TACT_H`, `TACT_ACT_D` | 4.3, 3.5 mm | key height and socket |
| `BAT` | 65 x 40 x 5 mm | battery bay size |
| `SPK_D`, `SPK_T` | 30, 5 mm | speaker cup |
| slide-switch lever | 2.0 x 1.5 mm | knob fit |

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
- Auto power-off after 5 minutes idle, and a spoken low-battery warning.
- Speak every switch change, for example "Practice. Letters only."

## What changed from the concept images

The concept images in `concept/` came first. The CAD replaces them where they differ:
- The learning keys are momentary, not push-on/push-off, so the board fits in 12.5 mm.
- The board is 277 x 161 mm instead of 290 x 180 mm.
- The number sign is a separate tile. It sits 7.4 mm from its own key's dots and
  12.8 mm from the key before it.
- The power switch is in the left edge and the volume wheel in the right edge.
