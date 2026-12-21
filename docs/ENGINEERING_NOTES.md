# Sparsh: engineering notes

A talking Braille practice board for blind and low-vision children. It works fully
offline: a child presses a key and hears its name, or forms a letter in the practice
cell and is told what to fix. It covers the 26 English letters and the 10 digits.

This repository holds the design: parametric CAD for every 3D-printed part, the exported
print files, a design review with stress tests, and the earlier concept images.

**Status: design v2.2, not yet printed or tested.** The CAD uses datasheet sizes for every
bought part, but the parts you buy may differ, so measure them before printing (see
"Still to measure"). No circuit board or firmware has been designed yet.

![Assembled board](../cad/out/preview/cad_assembled.png)

## What's where

| Folder | Contents |
|---|---|
| `cad/sparsh_cad.py` | Parametric CAD source (CadQuery). Every size is a named constant at the top; datasheet values are marked DS, my estimates ASSUMED. |
| `cad/out/stl/` | Print files in print orientation. The sheet, frame and case come in left and right halves, for beds of 180 x 180 mm or more. |
| `cad/out/onepiece/stl/` | The sheet, frame and case as one piece each, for beds of about 280 x 165 mm or more. Everything else comes from `cad/out/stl/`. |
| `cad/out/step/` | The same parts as STEP (for Fusion, FreeCAD or Onshape), plus `ASSEMBLY_sparsh.step` with every part in place. |
| `cad/out/ref/` | Blocks with the datasheet sizes of the bought parts. For checking and pictures only. |
| `cad/out/preview/` | Pictures: assembled, exploded, cross-sections, all printed parts, and two guides: `guide_controls.png` (outside) and `guide_inside.png` (inside). |
| `cad/logo_outline.json`, `cad/fonts/` | The "Sparsh" wordmark outline, and the font it comes from (Nunito ExtraBold, SIL Open Font License). |
| `docs/DESIGN_REVIEW.md` | Harsh design review: what would have failed, what changed and why. |
| `tests/stress_tests.py` | The numbers behind the review. Run it after any change. |
| `docs/history/concept/` | Earlier concept images and key-piece photos. Where they differ from the CAD, the CAD wins. |

## The board in numbers

- **Size:** 277 x 161 mm, 12.5 mm thick. The tops of the key dots are at 14.2 mm.
- **Learning keys:** 36 keys, 12 x 14 mm, with real-size Braille domes (1.5 mm wide,
  0.7 mm tall, 2.4 mm apart). A cut corner marks dot 1, so a key fits only one way.
  Each key sits on a 6 x 6 mm tactile switch (momentary, 260 gf). The digit keys are the
  a-j pieces.
- **Number signs:** four dots (3-4-5-6) printed on the top surface just left of each digit
  key, the same size as the key dots. Nothing moves, and there is no switch.
- **Practice cell:** 6 big dots, 11 mm across and 18 mm apart, on latching switches. A dot
  is flush when down and stands 1.0 mm up when raised. Its raised border has the same cut
  corner as the keys and the board, at the dot-1 corner.
- **CHECK:** a 20 mm dished button.
- **Top row:** power slider (inside a raised ring), mode slider and practice-set slider.
  The slider caps are captive: they can't be pulled off.
- **Right edge, front to back:** headphone jack, quieter button, louder button, USB-C port.
- **Sound:** a 28 mm speaker. Plugging in headphones silences it.
- **Logo:** "Sparsh" raised on the top surface, with the same name in Braille under it.
- **Power:** a new BIS-registered LiPo pouch cell, 62 x 40 x 5 mm, in its own walled bay.
  It charges from a normal phone charger.
- **Material:** PETG for every printed part (PLA softens at 55-60 °C).

## How the board is built

From the table up (see `cad/out/preview/cad_exploded.png` and `cad_sections.png`):

1. **Bottom case** (`shell_left`, `shell_right`): floor, walls, posts for the boards, the
   battery bay, the speaker cup, the charger cradle and the headphone-jack cradle. The
   right wall has holes for the jack, the two volume buttons and USB-C.
2. **Four circuit boards**, all with their tops at 4.5 mm: letters (plus the voice
   player), digits, practice + CHECK (plus the two sideways volume switches at its right
   edge), and controls (sliders and the brain). The jack sits on its own small board on
   the floor, and the amplifier module sits on the floor next to the speaker.
3. **Frame** (`frame_left`, `frame_right`), printed upside down. It rests on the boards
   between every key, so a hand leaning on the sheet pushes on the boards and posts, not
   on the switches. It also covers the battery bay with a solid slab, clamps the speaker,
   holds the charger and the jack down, and has a tab behind the jack.
4. **Top sheet** (`top_sheet_left`, `top_sheet_right`): a flat 3 mm plate printed face up.
   Everything a child touches is raised on its top: the number signs, the logo, the ridge
   between letters and digits, the practice-cell border, the ring around the power
   slider, and small bars beside the sliders that mark the positions.
5. **Keys, caps and sliders**: each has a flange under the top sheet, so it can't come out.
   The volume buttons have a flange inside the right wall for the same reason.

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
| Volume buttons | right edge | The front one, with a raised bar, is quieter. The back one, with a raised cross, is louder. They stand 0.8 mm out of the edge. |
| CHECK | right of the practice cell | Practice: press when the letter is done. Empty cell: repeats the question. Hold 2 s: skips it. Learn: repeats the last key. |
| Practice cell | right side | All dots start flush. Press a dot once: it pops up and is part of the letter. Press it again: it goes back down. |
| Letter and digit keys | left side | Press: the board says the letter or digit. The key springs back. |
| Headphone jack | right edge, front | Plug in headphones and the speaker goes quiet. It's at the front so the cable runs to the child, not across the keys. |
| USB-C port | right edge, back | Charge with a normal phone charger, with the power slider on or off. |

Each slider position is 2 mm from the next (switch datasheet). A child can tell the
position by feeling which end of the slot is empty, and by the bars beside it.

## The logo

- **Where:** top left, above the letter keys. That's the one large empty area (the battery
  is under it), it's where a sighted person looks first, and it is away from every
  control, so a child won't mistake it for one.
- **Lettering:** Nunito ExtraBold, a rounded, friendly typeface that stays legible when
  printed small. It is free to use, also commercially (SIL Open Font License, in
  `cad/fonts/`). The word is about 41 mm wide.
- **Braille:** "sparsh" in real-size Braille under the lettering, using only the letters the
  board teaches (no capital sign, no contractions). Reading it is a nice first exercise.
- **Height:** 0.5 mm, lower than the working marks (0.6 mm) and the dots (0.7 mm), so it
  doesn't compete for attention under the fingers.
- **Two-colour option:** in the slicer, add a filament change at 3.0 mm height on the top
  sheet. Every raised mark then prints in the second colour: logo, Braille, number signs,
  ridge, borders. It looks more finished, and helps low-vision children see the marks. It costs one
  filament swap per sheet. (The pictures colour the logo dark blue and the number signs
  orange only to point them out; one swap gives all raised marks the same colour.)

To change the text or font, edit `tools/make_logo_outline.py`, run it, then rebuild
the CAD.

## Bought parts

I chose these for being cheap, sold in India and documented by a datasheet. Prices are
what I found in December 2026 searches. Check them before buying; I could not find a
price for every part.

| Part | Qty | Choice and why | Price found |
|---|---|---|---|
| Brain | 1 | **Raspberry Pi Pico** (RP2040). 26 GPIO pins (Sparsh needs 25), runs straight off the battery (VSYS 1.8-5.5 V), 0.8 mA asleep, flat edges so it solders onto the controls board ([datasheet](https://www.electrokit.com/upload/quick/9f/1b/f0f1_41018074-TDS.pdf)). Why not an ESP32: see below. | ₹455 ([Robocraze](https://robocraze.com/products/raspberry-pi-pico)) |
| Voice player | 1 | **DFPlayer Mini** + microSD card. Plays the recorded clips. A teacher can change the voice, or the language, by copying new files to the card. | not found |
| Amplifier | 1 | **PAM8302 module**, 2.5 W mono class D, runs from 2.0-5.5 V, 4 mA idle, 1 µA shut down ([datasheet](https://www.mouser.com/datasheet/2/115/PAM8302A-247351.pdf)). Set its trim pot (or add a resistor divider) so full volume doesn't overdrive a 0.5 W speaker. | not found |
| Speaker | 1 | **28 mm, 8 ohm, 0.5-1 W.** Listings give 4-5.2 mm thickness; measure yours. | not confirmed ([example listing](https://www.flipkart.com/cam-cart-2pcs-8-ohm-0-5w-small-mini-speaker-28x4mm-stereo-audio-diy-sound-recorder-circuit-electronic-hobby-kit/p/itma1ce9c3f56a5f)) |
| Headphone jack | 1 | **PJ-307, 5-pin**: the version with two contacts that open when a plug goes in ([drawing](https://cdn.hackaday.io/files/1813827760247488/JW-PJ-307-5_35mm-stereo-pcb-socket.pdf)). One contact silences the speaker; the other tells the Pico headphones are in. The 3-pin PJ-307N3 has no contacts and won't work. Mounted on a small 1.0 mm board (about 11 x 14 mm). | not found in India |
| Key switches | 37 | **6 x 6 mm tactile, 4.3 mm tall, 260 gf, through-hole**: 36 keys and CHECK. Buy the 260 gf type on purpose: Robu's 6 x 6 x 5 mm listing is 1.3 N (about 130 gf), which may fire while a child is only reading. | about ₹3-4 each (Robu) |
| Volume switches | 2 | **Right-angle tactile switch, 3.5 x 6 mm family, at most 4.3 mm tall** ([APEM PHAP5-10 drawing](https://docs.rs-online.com/c018/A700000008823426.pdf)). An Indian-stock example is the SHOUHAN TS365ZJ, listed as 6.0 x 3.6 x 5.0 mm; its photo shows the same bracket style, so it's probably 3.6 mm tall. Measure one before ordering many. | ₹6.49 incl. GST ([Evelta](https://evelta.com/tactile-switch-2-pin-spst-right-angle-6-0x3-6x5-0-mm-ts365zj/)) |
| Practice-dot switches | 6, plus 6 spares | **5.8 x 5.8 mm self-locking push switch, 7.3 mm tall** (stem 2.3 mm above a 5.0 mm body), PB-22E60 type ([datasheet](https://cdn.icstop.com/upload/pdfs/e4/38/e438e7887fdfa5bd7d12a16f96e0c1af.pdf), [7.3 mm version](https://static.chipdip.ru/lib/463/DOC043463726.pdf)). Listings for "5.8 mm" switches range from 7.3 to 10.3 mm tall; only the 7.3 mm one fits. | not found |
| Slide switches | 2 + 1 | **SS12D00** (2-position: power, mode) and **SS13D07 type** (3-position: practice set), with a 2 mm lever ("G2") ([C&K datasheet](https://media.distrelec.com/Web/Downloads/_t/ds/ss_eng_tds.pdf)). | SS12D00 ₹8.56 + tax ([Sharvi](https://sharvielectronics.com/product/ss-12d00-mini-spdt-slide-switch-vertical-pcb-mountable/)); 3-position ₹4, minimum 4 ([hnhcart](https://www.hnhcart.com/collections/slide-toggle-switch)) |
| Charger | 1 | **TP4056 USB-C module with protection**, about 28 x 17 mm. Change its RPROG resistor to 2.4 kohm (0.5 A), and wire an NTC on the cell to its TEMP pin. | ₹24 ([techtonions](https://techtonions.com/product/tp4056-c-type-charger-module)) |
| Battery | 1 | **LiPo 504060, 62 x 40 x 5 mm with protection board**, BIS-registered (IS 16046). The spec I used is a 1400 mAh cell that allows 0.5 C charging between 0 and 45 °C ([fpbattery spec](https://www.fpbattery.com/wp-content/uploads/2024/04/fpbattery-504060-3.7V-1400mAh-Lithium-Polymer-Battery-Specification.pdf)). The tests assume only 1000 mAh, to cover weaker cells. | not found for this size |
| Filament | up to 410 g | **PETG**. 410 g is the solid volume of every part; with infill the real figure is lower (the slicer will tell you). | ₹888/kg excl. GST ([REES52, Creality CR-PETG](https://rees52.com/products/creality-cr-petg-3d-printer-filament-1-75mm-high-strength-smooth-finish-1kg-spool-for-precision-printing-black-rs6762)), so at most about ₹430 incl. GST |
| Circuit boards | 4 + 1 small | Letters, digits, practice + CHECK, controls, and the jack's board. **Not designed yet.** | not priced |
| Small parts | | P-MOSFET for the power slider (the slide switch is rated only 0.3 A), MOSFET to switch the DFPlayer and amplifier off in sleep, 39 diodes for the key matrix, coupling capacitors and series resistors for the headphone lines, NTC thermistor, resistors, a bulk capacitor at the DFPlayer, wires and connectors, about 30 M2 x 10 self-tapping screws, 4 rubber feet (10 mm), double-sided foam tape. | not priced |

**Cost so far:** the parts with a price I could find add up to about ₹1,100: Pico ₹455,
37 key switches about ₹120-145, 2 volume switches ₹13, 3 slide switches about ₹36,
charger ₹24, and at most ₹430 of filament. Still unpriced: battery, DFPlayer, amplifier,
speaker, jack, latching switches, microSD card, the circuit boards, small parts, screws
and shipping. **I can't say yet whether the ₹2,000-3,000 target is met.** The circuit
boards are the biggest unknown.

### Why a Raspberry Pi Pico and not an ESP32

An ESP32 would work, but for this board the Pico is the better fit:
- **Pins.** Sparsh needs 25 input/output pins. The Pico has 26, all usable. On the common
  ESP32 boards (ESP32-WROOM-32), six pins are taken by the flash memory, four are
  input-only with no pull-up resistors, and five decide how the chip boots, so a key held
  down at power-on can stop it starting. The small ESP32-C3 boards have about 13 pins:
  not enough.
- **Battery.** The Pico runs straight off the LiPo through its own regulator (1.8-5.5 V)
  and draws 0.8 mA asleep (datasheet). Most cheap ESP32 boards use an AMS1117 regulator,
  which needs about 4.3 V to give 3.3 V, so it can't regulate properly from a LiPo, and
  draws about 5 mA by itself
  ([guide](https://www.informaticait.it/img/guide/esp32-power-consumption-deep-sleep-battery-life.pdf)).
  At 5 mA, a sleeping board would be flat in about a week instead of 41 days.
- **Wi-Fi and Bluetooth are the ESP32's main advantage**, and Sparsh is offline by design.
- **Price** is not the deciding factor: a Robocraze guide lists both the Pico and the
  ESP32-C3 SuperMini under ₹500
  ([Robocraze](https://robocraze.com/blogs/post/cheapest-microcontroller-boards-india)).
- If you ever want a wireless feature (say, a teacher's phone app), the **Pico W** has the
  same size and pin layout, so it drops into the same place.

## Printing

**Halves or one piece?** The board is 277 x 161 mm, bigger than most printer beds
(180-256 mm), so by default the top sheet, frame and case come in left and right halves.
If your bed is about 280 x 165 mm or more (for example a 300 x 300 mm printer; the common
256 x 256 mm printers are too small), print the one-piece files in
`cad/out/onepiece/stl/` instead. One piece is better: the halves leave a hairline seam
across the top surface, between the h and i columns, that a child can feel. If you print
halves, sand the seam flush.

| Part | Qty | Orientation | Notes |
|---|---|---|---|
| `key_a` ... `key_j` | 2 each | top up | the second set are the digit keys 1-9, 0 |
| `key_k` ... `key_z` | 1 each | top up | |
| `practice_cap` | 6 | top up | |
| `check_cap` | 1 | top up | |
| `volume_cap_quieter`, `volume_cap_louder` | 1 each | flange down | bar = quieter, cross = louder |
| `slider_cap` | 3 | flange down | power, mode, practice set |
| `top_sheet_left`, `top_sheet_right` (or `onepiece/top_sheet`) | 1 each | face up (as exported) | number signs, logo and all touch marks are on top |
| `frame_left`, `frame_right` (or `onepiece/frame`) | 1 each | upside down (as exported) | |
| `shell_left`, `shell_right` (or `onepiece/shell`) | 1 each | floor down | |
| `splice_bar` | 2 | flat | joins the case halves (halves only) |

Every part prints without supports (checked by `stress_tests.py`, section 10).

Suggested settings (starting points, not tested):
- Keys and caps: 0.08-0.12 mm layers, 100% infill, 0.4 mm nozzle.
- Top sheet: 0.2 mm layers, then switch to 0.08-0.12 mm for the top 1 mm (variable layer
  height or a height-range modifier), so the dots and the logo come out round. The touch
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

1. In the bottom case, fix these with double-sided foam tape so nothing falls out in
   step 7: the battery on its pad in its bay, the speaker in its cup, the charger in its
   cradle (USB-C in the right wall), and the amplifier next to the speaker. Trim the
   jack's pins to about 0.8 mm under its small board, set the board on the floor between
   its two rails, and slide it forward until the collar is flush with the outside of the
   wall; tape it there too. When you close the case, a tab on the frame drops in behind
   it and takes the push of the plug.
2. Push the two volume caps into their holes in the right wall from inside: the bar at
   the front, the cross behind it. Put a strip of masking tape over the holes from
   outside to hold them while you turn the case over.
3. Lay the top sheet face down on a soft cloth, so the dots aren't crushed.
4. Drop in from the back: each key (its cut corner matches the hole), the 6 practice caps,
   the CHECK cap and the 3 slider caps.
5. Lay the frame on top, the same way up as it came off the printer.
6. Lay the four circuit boards on the frame, switches down into its openings. Each slide
   switch's lever goes into the socket under its cap. Plug in the wires from the case.
7. Turn the bottom case over and lower it onto the stack.
8. Fit the screws through the floor. Don't over-tighten them: PETG threads strip. Peel off
   the tape, put the rubber feet in the four recesses, and turn the board over.

## Running the checks

```
python tests/stress_tests.py      # no extra packages; exits 1 if any check fails

pip install cadquery==2.8.0 matplotlib
python cad/sparsh_cad.py            # rebuilds STL, STEP, clash check, sections (~3 min)
python cad/render_cad.py            # rebuilds the pictures
```

Current result: every hard check passes, with 4 warnings: practice-dot switch life (two
usage levels), the push strength of the side volume switches, and headphone loudness
(see the review, section 0).

## Still to measure

These constants in `cad/sparsh_cad.py` come from one maker's datasheet or from my
estimate. Measure the part you actually buy, change the constant and re-run both scripts.

| Constant | Value now | Source | Why it matters |
|---|---|---|---|
| `LATCH_H`, `LATCH_DROP`, `LATCH_STROKE`, `LATCH_STEM` | 7.3, 1.0, 1.9, 2.9 x 3.6 mm | DS (PB-22E60) | practice-dot height and clearance (only 0.4 mm at full press) |
| `TACT_H`, `TACT_ACT_D`, `TACT_TRAVEL` | 4.3, 3.5, 0.35 mm | DS (generic) | key height |
| `SIDE_SW`, `SIDE_ACT`, `SIDE_AXIS` | body 5.95 x 7.3 x 4.3, plunger 1.4 long, axis 2.5 mm up | DS (APEM) except the axis, ASSUMED | volume buttons: the switch must sit so its plunger is 0.15 mm from the cap |
| `JACK_BODY`, `JACK_COLLAR` | 10.9 x 12.0 x 6.0, collar 6.0 x 3.1 mm | DS (XKB, Jinwei) except the height, ASSUMED | jack cradle and the hole in the wall |
| `SLIDE_FRAME`, `SLIDE_LEVER` | 9.0 x 3.6 x 3.5 (2-pos), 12.1 x 3.5 x 3.5 (3-pos), lever 1.5 x 1.5 x 2.0 mm | DS (C&K); clones vary | slider sockets and frame openings |
| `PICO` height, `PICO_USB_ROOM` | 4.2, 2.0 mm | ASSUMED | frame opening over the Pico |
| `DFP` height, `AMP` | 3.6 mm; 22 x 15 x 3 mm | ASSUMED | frame opening; amplifier spot |
| `CHG` | 28 x 17 x 1.0 mm + 3.2 mm USB-C | listing sizes | charger cradle and the USB-C hole |
| `BAT` | 62 x 40 x 5 mm | DS (fpbattery) | battery bay |
| `SPK_D`, `SPK_T` | 28, 5.2 mm | DS (one maker); listings say 4-5.2 | speaker cup; add foam if yours is thinner |

## Still to decide or design

- **Circuit boards.** The frame sits flat on the boards except at its openings. So every
  part other than the switches and modules must sit inside an opening (each key's opening
  has 3-5 mm free around the switch, enough for its diode), in the pocket at the right end
  of the controls board, or on the underside, no taller than 1.1 mm. Cable connectors need
  notches in the frame, which I'll add once the board layout exists.
- **Audio circuit.** DFPlayer DAC outputs, through coupling capacitors and series resistors,
  go to the jack's tip and ring. The tip's contact passes the sound on to the amplifier
  while no plug is in. The ring's contact goes to a Pico pin, so the firmware knows
  headphones are in. Keep the audio wires short and twisted, away from the key wiring.
- **Running while charging.** A TP4056 charger may not finish charging while the board is
  on and drawing current. A two-part load-sharing circuit on the controls board (a diode
  and a P-MOSFET) fixes this; until then, switch the board off to charge.
- **Firmware:** not written. The rules are below.
- **Your approval** of the pop-up practice dots and CHECK. (The cut corner is approved.)

## Firmware rules from the review

- Speak on every key press that lasts at least 80 ms. Speak the most recent key only.
- Practice: never give more than 2 corrections. Give a mirror hint for d/f, e/i, h/j and
  r/w. Holding CHECK for 2 s skips the question. After 20 s, say which dots are still up.
- Digits: the board says "make 3" and accepts the c pattern (dots 1-4), because it already
  knows it asked for a digit. In digits mode it sometimes asks "make the number sign"
  (dots 3-4-5-6), and its hints remind the child that real Braille puts the number sign
  first.
- With headphones in, cap the volume (children's headphones are commonly limited to
  85 dB; measure on the first board).
- Sleep after 5 minutes idle, with the DFPlayer and amplifier switched off; only CHECK
  wakes the board, so a bag pressing the volume buttons can't. Spoken low-battery warning.
- Speak every switch change, for example "Practice. Letters only."

## What changed from the concept images

The concept images in `docs/history/concept/` came first. The CAD replaces them where they differ:
- The learning keys are momentary, not push-on/push-off, so the board fits in 12.5 mm.
- The board is 277 x 161 mm instead of 290 x 180 mm.
- The number sign is printed as dots on the board surface. It sits 7.4 mm from its own
  key's dots and 12.8 mm from the key before it.
- The sliders are in the top row; the volume buttons, headphone jack and USB-C port are in
  the right edge.
