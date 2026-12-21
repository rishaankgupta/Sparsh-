# Sparsh

A talking Braille practice board for blind and low-vision children. It works fully
offline: a child presses a key and hears its name, or forms a letter in the practice
cell and is told what to fix. It covers the 26 English letters and the 10 digits.

This repository holds the design: parametric CAD for every 3D-printed part, the exported
print files, a design review with stress tests, and the earlier concept images.

**Status: design v2, not yet printed or tested.** The CAD uses datasheet sizes for every
bought part, but the parts you buy may differ, so measure them before printing (see
"Still to measure"). No circuit board or firmware has been designed yet.

![Assembled board](cad/out/preview/cad_assembled.png)

## What's where

| Folder | Contents |
|---|---|
| `cad/sparsh_cad.py` | Parametric CAD source (CadQuery). Every size is a named constant at the top; datasheet values are marked DS, my estimates ASSUMED. |
| `cad/out/stl/` | Print files, already in print orientation. |
| `cad/out/step/` | The same parts as STEP (for Fusion, FreeCAD or Onshape), plus `ASSEMBLY_sparsh.step` with every part in place. |
| `cad/out/ref/` | Blocks with the datasheet sizes of the bought parts (boards, switches, modules, battery, speaker). For checking and pictures only. |
| `cad/out/preview/` | Pictures: assembled, exploded, cross-sections, all printed parts, and two guides: `guide_controls.png` (outside) and `guide_inside.png` (inside). |
| `cad/out/parts.json`, `clash_report.json` | Per-part quantity, size and weight; part overlaps (none). |
| `review/DESIGN_REVIEW.md` | Harsh design review: what would have failed, what changed and why. |
| `review/stress_tests.py` | The numbers behind the review. Run it after any change. |
| `concept/` | Earlier concept images and key-piece photos. Where they differ from the CAD, the CAD wins. |

## The board in numbers

- **Size:** 277 x 161 mm, 12.5 mm thick. The tops of the key dots are at 14.2 mm.
- **Learning keys:** 36 keys, 12 x 14 mm, with real-size Braille domes (1.5 mm wide,
  0.7 mm tall, 2.4 mm apart). A cut corner marks dot 1, so a key fits only one way.
  Each key sits on a 6 x 6 mm tactile switch (momentary, 260 gf). The digit keys are the
  a-j pieces.
- **Number signs:** four dots (3-4-5-6) printed on the top surface just left of each digit
  key, the same size as the key dots. Nothing moves, there is no switch, and there is no
  separate piece.
- **Practice cell:** 6 big dots, 11 mm across and 18 mm apart, on latching switches. A dot
  is flush when down and stands 1.0 mm up when raised.
- **CHECK:** a 20 mm dished button.
- **Top row:** power slider (inside a raised ring), mode slider, practice-set slider, and
  two volume buttons. The slider caps are captive: they can't be pulled off.
- **Power:** a new BIS-registered LiPo pouch cell, 62 x 40 x 5 mm, in its own walled bay.
  It charges from a normal phone charger through USB-C on the right edge.
- **Material:** PETG for every printed part (PLA softens at 55-60 °C).

## How the board is built

From the table up (see `cad/out/preview/cad_exploded.png` and `cad_sections.png`):

1. **Bottom case** (`shell_left`, `shell_right`): floor, walls, posts for the boards, the
   battery bay, the speaker cup and the charger cradle.
2. **Four circuit boards**, all with their tops at 4.5 mm: letters (plus the voice
   player), digits, practice + CHECK, and controls (sliders, brain, volume buttons).
3. **Frame** (`frame_left`, `frame_right`), printed upside down. It rests on the boards
   between every key, so a hand leaning on the sheet pushes on the boards and posts, not
   on the switches. It also covers the battery bay with a solid slab, clamps the speaker and holds
   the charger down.
4. **Top sheet** (`top_sheet_left`, `top_sheet_right`): a flat 3 mm plate printed face up.
   Everything a child touches is raised on its top: the number signs, the ridge between
   letters and digits, the practice-cell border with a dot-1 triangle, the ring around
   the power slider, and small bars beside the sliders that mark the positions.
5. **Keys, caps and sliders**: each has a flange under the top sheet, so it can't come out.

About 30 M2 x 10 self-tapping screws go in from below and clamp the whole stack. No
screw heads are on the top.

The slider position marks are bars, not round dots, so they can't be mistaken for Braille.

## Controls and how a child uses them

See `cad/out/preview/guide_controls.png`.

| Control | Where | How it's used |
|---|---|---|
| Power slider | top row, left, inside a raised ring | Right = ON (one bar marks that end); the board says "Sparsh on". Left = OFF: the battery is disconnected from the circuit. |
| Mode slider | top row | Left = Learn (1 bar). Right = Practice (2 bars). The board says the mode. |
| Practice-set slider | top row | Left = mixed (1 bar), middle = letters only (2 bars, in front of the slot), right = digits only (3 bars). |
| Volume buttons | top row, right | Left button with a raised bar = quieter. Right button with a raised cross = louder. |
| CHECK | right of the practice cell | Practice: press when the letter is done. Empty cell: repeats the question. Hold 2 s: skips it. Learn: repeats the last key. |
| Practice cell | right side | All dots start flush. Press a dot once: it pops up and is part of the letter. Press it again: it goes back down. |
| Letter and digit keys | left side | Press: the board says the letter or digit. The key springs back. |
| USB-C port | right edge | Charge with a normal phone charger, with the power slider on or off. |

Each slider position is 2 mm from the next (switch datasheet). A child can tell the
position by feeling which end of the slot is empty, and by the bars beside it.

There is no headphone jack in v2. See the review (item M4) for why, and what it would take.

## Bought parts

I chose these for being cheap, sold in India and documented by a datasheet. Prices are
what I found in December 2026 searches. Check them before buying; I could not find a
price for every part.

| Part | Qty | Choice and why | Price found |
|---|---|---|---|
| Brain | 1 | **Raspberry Pi Pico** (RP2040). 26 GPIO pins (Sparsh needs 24), runs straight off the battery (VSYS 1.8-5.5 V), 0.8 mA asleep, flat edges so it solders onto the controls board ([datasheet](https://www.electrokit.com/upload/quick/9f/1b/f0f1_41018074-TDS.pdf)). | ₹455 ([Robocraze](https://robocraze.com/products/raspberry-pi-pico)); ₹349 was Robu's 2021 launch price |
| Voice player | 1 | **DFPlayer Mini** + microSD card. Plays the recorded clips and drives the speaker directly; 20 x 20 mm. | not found |
| Speaker | 1 | **28 mm, 8 ohm, 0.5-1 W.** Listings give 4-5.2 mm thickness; measure yours. | not confirmed ([example listing](https://www.flipkart.com/cam-cart-2pcs-8-ohm-0-5w-small-mini-speaker-28x4mm-stereo-audio-diy-sound-recorder-circuit-electronic-hobby-kit/p/itma1ce9c3f56a5f)) |
| Key switches | 39 | **6 x 6 mm tactile, 4.3 mm tall, 260 gf, through-hole**: 36 keys, CHECK and 2 volume buttons. Buy the 260 gf type on purpose: Robu's 6 x 6 x 5 mm listing is 1.3 N (about 130 gf), which may fire while a child is only reading. | about ₹3-4 each (Robu) |
| Practice-dot switches | 6, plus 6 spares | **5.8 x 5.8 mm self-locking push switch, 7.3 mm tall** (stem 2.3 mm above a 5.0 mm body), PB-22E60 type ([datasheet](https://cdn.icstop.com/upload/pdfs/e4/38/e438e7887fdfa5bd7d12a16f96e0c1af.pdf), [7.3 mm version](https://static.chipdip.ru/lib/463/DOC043463726.pdf)). Listings for "5.8 mm" switches range from 7.3 to 10.3 mm tall; only the 7.3 mm one fits. | not found |
| Slide switches | 2 + 1 | **SS12D00** (2-position: power, mode) and **SS13D07 type** (3-position: practice set), with a 2 mm lever ("G2") ([C&K datasheet](https://media.distrelec.com/Web/Downloads/_t/ds/ss_eng_tds.pdf)). | SS12D00 ₹8.56 + tax ([Sharvi](https://sharvielectronics.com/product/ss-12d00-mini-spdt-slide-switch-vertical-pcb-mountable/)); 3-position ₹4, minimum 4 ([hnhcart](https://www.hnhcart.com/collections/slide-toggle-switch)) |
| Charger | 1 | **TP4056 USB-C module with protection**, about 28 x 17 mm. Change its RPROG resistor to 2.4 kohm (0.5 A), and wire an NTC on the cell to its TEMP pin. | ₹24 ([techtonions](https://techtonions.com/product/tp4056-c-type-charger-module)) |
| Battery | 1 | **LiPo 504060, 62 x 40 x 5 mm with protection board**, BIS-registered (IS 16046). The spec I used is a 1400 mAh cell that allows 0.5 C charging between 0 and 45 °C ([fpbattery spec](https://www.fpbattery.com/wp-content/uploads/2024/04/fpbattery-504060-3.7V-1400mAh-Lithium-Polymer-Battery-Specification.pdf)). The tests assume only 1000 mAh, to cover weaker cells. | not found for this size |
| Filament | up to 411 g | **PETG**. 411 g is the solid volume of every part; with infill the real figure is lower (the slicer will tell you). | ₹888/kg excl. GST ([REES52, Creality CR-PETG](https://rees52.com/products/creality-cr-petg-3d-printer-filament-1-75mm-high-strength-smooth-finish-1kg-spool-for-precision-printing-black-rs6762)), so at most about ₹430 incl. GST |
| Circuit boards | 4 | Letters, digits, practice + CHECK, controls. **Not designed yet.** | not priced |
| Small parts | | P-MOSFET for the power slider (the slide switch is rated only 0.3 A), MOSFET to switch the DFPlayer off in sleep, 39 diodes for the key matrix, NTC thermistor, resistors, a bulk capacitor at the DFPlayer, wires and connectors, about 30 M2 x 10 self-tapping screws, 4 rubber feet (10 mm), double-sided foam tape. | not priced |

**Cost so far:** the parts with a price I could find add up to about ₹1,100: Pico ₹455,
39 tactile switches about ₹130-150, 3 slide switches about ₹36, charger ₹24, and at most
₹430 of filament. Still
unpriced: battery, DFPlayer, speaker, latching switches, microSD card, the 4 circuit
boards, small parts, screws and shipping. **I can't say yet whether the ₹2,000-3,000
target is met.** The circuit boards are the biggest unknown.

## Printing

With the default `SPLIT = True`, the biggest part is 161 mm long, so a 180 x 180 mm bed is
enough. If your bed is at least 280 x 165 mm, set `SPLIT = False` in `cad/sparsh_cad.py`
and re-run it to get one-piece sheet, frame and case.

| Part | Qty | Orientation | Notes |
|---|---|---|---|
| `key_a` ... `key_j` | 2 each | top up | the second set are the digit keys 1-9, 0 |
| `key_k` ... `key_z` | 1 each | top up | |
| `practice_cap` | 6 | top up | |
| `check_cap` | 1 | top up | |
| `volume_cap_quieter`, `volume_cap_louder` | 1 each | top up | bar = quieter, cross = louder |
| `slider_cap` | 3 | flange down | power, mode, practice set |
| `top_sheet_left`, `top_sheet_right` | 1 each | face up (as exported) | the number signs and all touch marks are on top |
| `frame_left`, `frame_right` | 1 each | upside down (as exported) | |
| `shell_left`, `shell_right` | 1 each | floor down | |
| `splice_bar` | 2 | flat | joins the case halves (split version only) |

Every part prints without supports (checked by `stress_tests.py`, section 10).

Suggested settings (starting points, not tested):
- Keys and caps: 0.08-0.12 mm layers, 100% infill, 0.4 mm nozzle.
- Top sheet: 0.2 mm layers, then switch to 0.08-0.12 mm for the top 1 mm (variable layer
  height or a height-range modifier), so the number-sign dots come out round. The touch
  surface is the last layer the printer lays, which is rougher than a bed-side surface.
  Ironing may help; I don't know how it behaves around the dots, so test it.
- Frame and case: 0.2 mm layers, 4 walls, 25-30% infill.

**First test print, before anything else:** `key_b`, `key_q`, and a piece of
`top_sheet_left` with one number sign (in the slicer, cut it to about x = 29-53 mm,
y = 7-23 mm). Let a Braille reader feel them, and try to pick a dot off with a fingernail
(review item M7). If the dots fail, set `DOTS = "balls"` and use 1.5 mm stainless steel
balls set in glue.

## Assembly

See `cad/out/preview/guide_inside.png` for where each part sits.

1. In the bottom case, fix the battery on a foam pad in its bay, the speaker in its cup
   and the charger module in its cradle (USB-C port in the right wall), all with
   double-sided foam tape, so nothing falls out in step 6.
2. Lay the top sheet halves face down on a soft cloth, so the dots aren't crushed.
3. Drop in from the back: each key (its cut corner matches the hole), the 6 practice caps,
   the CHECK cap, the 2 volume caps (the bar goes in the hole nearer the sliders, the
   cross in the hole nearer the speaker grille) and the 3 slider caps.
4. Lay the frame halves on top, the same way up as they came off the printer.
5. Lay the four circuit boards on the frame, switches down into its openings. Each slide
   switch's lever goes into the socket under its cap. Plug in the wires from the case.
6. Turn the bottom case over and lower it onto the stack.
7. Fit the screws through the floor. Don't over-tighten them: PETG threads strip. Put
   the rubber feet in the four recesses, and turn the board over.

## Running the checks

```
python review/stress_tests.py      # no extra packages; exits 1 if any check fails

pip install cadquery==2.8.0 matplotlib
python cad/sparsh_cad.py            # rebuilds STL, STEP, clash check, sections (~2 min)
python cad/render_cad.py            # rebuilds the pictures
```

Current result: every hard check passes, with 2 warnings about the practice-dot switch
life (see the review, item W1).

## Still to measure

These constants in `cad/sparsh_cad.py` come from one maker's datasheet or from my
estimate. Measure the part you actually buy, change the constant and re-run both scripts.

| Constant | Value now | Source | Why it matters |
|---|---|---|---|
| `LATCH_H`, `LATCH_DROP`, `LATCH_STROKE`, `LATCH_STEM` | 7.3, 1.0, 1.9, 2.9 x 3.6 mm | DS (PB-22E60) | practice-dot height and clearance (only 0.4 mm at full press) |
| `TACT_H`, `TACT_ACT_D`, `TACT_TRAVEL` | 4.3, 3.5, 0.35 mm | DS (generic) | key height |
| `SLIDE_FRAME`, `SLIDE_LEVER` | 9.0 x 3.6 x 3.5 (2-pos), 12.1 x 3.5 x 3.5 (3-pos), lever 1.5 x 1.5 x 2.0 mm | DS (C&K); clones vary | slider sockets and frame openings |
| `PICO` height, `PICO_USB_ROOM` | 4.2, 2.0 mm | ASSUMED | frame opening over the Pico |
| `DFP` height | 3.6 mm | ASSUMED | frame opening |
| `CHG` | 28 x 17 x 1.0 mm + 3.2 mm USB-C | listing sizes | charger cradle and the USB-C hole |
| `BAT` | 62 x 40 x 5 mm | DS (fpbattery) | battery bay |
| `SPK_D`, `SPK_T` | 28, 5.2 mm | DS (one maker); listings say 4-5.2 | speaker cup; add foam if yours is thinner |

## Still to decide or design

- **Circuit boards.** The frame sits flat on the boards except at its openings. So every
  part other than the switches and modules must sit inside an opening (each key's opening
  has 3-5 mm free around the switch, enough for its diode) or on the underside, no
  taller than 1.1 mm. Cable connectors need notches in the frame, which I'll add once the
  board layout exists (they print without supports).
- **Running while charging.** A TP4056 charger may not finish charging while the board is
  on and drawing current. A two-part load-sharing circuit on the controls board (a diode
  and a P-MOSFET) fixes this; until then, switch the board off to charge.
- **Firmware:** not written. The rules are below.
- **Your approval** of the cut corner on the keys, the pop-up practice dots and CHECK.

## Firmware rules from the review

- Speak on every key press that lasts at least 80 ms. Speak the most recent key only.
- Practice: never give more than 2 corrections. Give a mirror hint for d/f, e/i, h/j and
  r/w. Holding CHECK for 2 s skips the question. After 20 s, say which dots are still up.
- Sleep after 5 minutes idle, with the DFPlayer's power cut; CHECK wakes the board.
  Spoken low-battery warning.
- Speak every switch change, for example "Practice. Letters only."

## What changed from the concept images

The concept images in `concept/` came first. The CAD replaces them where they differ:
- The learning keys are momentary, not push-on/push-off, so the board fits in 12.5 mm.
- The board is 277 x 161 mm instead of 290 x 180 mm.
- The number sign is printed as dots on the board surface. It sits 7.4 mm from its own
  key's dots and 12.8 mm from the key before it.
- The sliders and two volume buttons are in the top row, and there is no headphone jack.
