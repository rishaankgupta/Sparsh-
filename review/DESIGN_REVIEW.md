# Sparsh design review (December 2026)

This is a deliberately harsh review of the design, updated for each version. Section 0 is
the latest (v2). Sections 0b, 1 and 2 are the earlier reviews, with notes where v2
changed something.

How to read it:
- **Verified** means I checked a datasheet, listing or standard, or computed it in
  `stress_tests.py` (in this folder; run `python stress_tests.py`).
- **Assumed** means my estimate. It must be measured on a real part or prototype.
- **I don't know** means I could not find a reliable answer.
- The "reviewer" sections are my simulation of how those people would react. They are not
  real feedback. Only a printed prototype in front of blind children and a Braille teacher
  gives real feedback.

---

## 0. Update v2: number signs as plain dots, parts chosen, checks re-run

### Number signs are now plain dots printed on the top surface (your request)

- You were right that the pillars were needless complexity. They came from one choice of
  mine: a single top plate carried both the touch surface and all the structure under it
  (ribs, towers, holders). That plate had to print face down, so nothing could be raised
  on the touch side.
- v2 splits it into two prints. Neither needs supports:
  - a flat 3 mm **top sheet**, printed face up. Every touch mark is raised on its top:
    the 10 number signs (4 dots each, the same size as the key dots), the ridge, the
    practice-cell border, the power-slider ring and the slider position bars;
  - a **frame**, printed upside down, carrying all the structure.
- Removed: the 10 sign pillars, the 10 cut-outs in the digits board and the separate
  battery cover.
- Costs: one more large part to print (the frame halves, about 109 g if printed solid). The touch
  surface is now the printer's last layer, which is rougher than a bed-side surface, so
  it needs fine top layers, and perhaps ironing (untested).
- Rejected again: printing the old ribbed plate face up (it needs supports under the
  battery, speaker and module areas), and a top skin glued onto a frame (a glue joint
  that can peel).

### Parts chosen

Full list with links and prices: README, "Bought parts".
- **Raspberry Pi Pico:** 26 GPIO pins, of which Sparsh needs 24 (stress test 7). It runs
  straight off the LiPo and draws 0.8 mA asleep (datasheet).
- **DFPlayer Mini** for the voice, with a 28 mm 8 ohm speaker.
- **6 x 6 x 4.3 mm tactile switches, 260 gf,** for the 36 keys, CHECK and both volume
  buttons.
- **5.8 mm latching switches, 7.3 mm tall** (PB-22E60 type) for the practice dots.
- **SS12D00 and SS13D07 slide switches** with 2 mm levers.
- **TP4056 USB-C charger module** with protection, and a **BIS-registered LiPo 504060**
  (62 x 40 x 5 mm) with its own protection board.

### Changes forced by the datasheets (I had guessed these before)

- The latching switch's lock travel is 1.0 mm, not the 1.5 mm I had assumed, so a raised
  practice dot stands 1.0 mm proud. Its body is 5.0 mm and the switch 7.3 mm tall, so the
  practice board now sits at the same height as the other boards.
- The slide switches are rated 0.3 A, so the power slider switches a P-MOSFET instead of
  the battery current.
- TP4056 modules charge at 1 A as sold, and the cell allows 0.5 C. Change the module's
  RPROG resistor to 2.4 kohm (0.5 A), and wire an NTC to its TEMP pin: the cell may only
  be charged between 0 and 45 °C.
- The DFPlayer draws 20 mA when idle, which would flatten a sleeping board in about
  1.6 days. The Pico now cuts the DFPlayer's power in sleep: 41 days asleep (computed).
- **Headphone jack dropped. M4 is now deferred, not fixed.** The PJ-320A jack has no
  switch contact, and the DFPlayer's speaker output is bridged, so a jack can't simply
  silence the speaker. Doing it properly needs a separate amplifier with a shutdown pin
  (for example a PAM8302) and a switched jack.
- **Volume is two buttons** (raised bar = quieter, raised cross = louder) instead of an
  edge wheel. I found no drawing of any thumbwheel potentiometer, so its holder could not
  be designed. The buttons reuse the key switch, need no hole in the edge, and still let
  a teacher turn ten boards down.
- The charger moved to the right wall, so the USB-C port is on the right edge.

### A flaw in my v1 and v1.1 designs, found while doing v2

**N1. The plate over the battery was barely supported.** (Computed, stress test 3)
- It was a 2 mm skin spanning about 89 x 51 mm, with about 1.2 mm to the battery cover.
  A 50 N lean (assumed load) would bend it about 1.6 mm: enough to press on the cell.
- v2: the bay walls carry the frame's slab. The span is now 66 x 43 mm, under the sheet
  and slab together: 0.28 mm at 50 N, against a 0.40 mm gap to a cell that has swollen 10%.

### Results of the checks (`stress_tests.py` and the CAD build)

- **Every hard check passes.** The CAD finds 0 overlapping parts at rest, and 0 collisions
  with every key, cap and slider moved through its full travel. Every part prints without
  supports, and the largest is 161 mm long.
- **From datasheets:** heights and travels of the switches, pin count (24 of 26), sleep
  current, charge limits.
- **Computed from assumed inputs (must be measured):** sheet flex, screw pull-out (about
  94 N each), dome strength (18-35 N), battery life in use (11-15 hours).
- **2 warnings,** both about W1 below.

### Still weak in v2

- **W1. The practice-dot switches wear out.** They are rated 10,000 cycles (datasheet).
  Dot 1 is in 21 of the 26 letters, so at an assumed 30-60 characters a day it lasts
  about 80-160 school days. The long-life C&K PVB6 (100,000 cycles) is 12.5 mm tall and
  doesn't fit. Mitigation: 6 spare switches per board; they are through-hole parts on a
  small separate board.
- **W2. The circuit boards must fit the frame.** The frame rests flat on the boards, so
  every part other than the switches and modules must sit inside a frame opening or on
  the board's underside (at most 1.1 mm tall). The CAD has no notches for cable
  connectors yet; they get added once the board layout exists.
- **W3. Running while charging.** A TP4056 may not finish charging while the board is on
  and drawing current. A load-sharing circuit (a diode and a P-MOSFET) fixes it; until
  then, switch off to charge.
- **W4. The touch surface** of the face-up sheet: I don't know how smooth it will be
  until it is printed.
- **W5. Bought parts vary between sellers.** "5.8 mm" latching switches are sold from 7.3
  to 10.3 mm tall, and only 7.3 mm fits. Speakers are 4-5.2 mm thick. Slide-switch clones
  vary. Measure before printing (README, "Still to measure").
- **W6. How digits are practised** in the single practice cell is not decided: number
  sign first and then the digit, or the digit's pattern alone. The switch-life estimate
  assumes the child forms the number sign too, which is the worse case.
- **W7. Cost is not known.** The parts with a price I could find come to about ₹1,100;
  the battery, DFPlayer, speaker, latching switches, microSD card, the 4 circuit boards
  and the small parts are unpriced.
- Unchanged from before: dot strength (M7), reading force (M3), water (M10), which Braille
  script schools teach first (M9) and the BIS toy rules (m6).

### Simulated second look at v2 (my reasoning, not real feedback)

- **Circuit-board designer:** "Your frame sits on my board. Give me a keep-out drawing,
  and notches for the cables." (W2)
- **3D-printing engineer:** "Print the last millimetre of the sheet at fine layers, and
  test ironing on the number-sign test piece first." (W4)
- **Braille teacher:** "The volume buttons are good: I can turn ten boards down. I still
  want headphones." (M4)
- **Repair technician:** "Put spare latching switches in the box, and label the four
  boards." (W1)
- **Product-safety engineer:** "Keys and caps are captive, and the cell sits under a slab
  and charges at 0.5 A with a temperature cut-off. Now make sure the cell you buy is
  BIS-registered, not an unmarked one." (C2)

---

## 0b. Update v1.1 (history: v2 replaced the sign pillars, the battery cover, the jack and the volume wheel)

**Number signs are now printed as part of the bottom case** (your request).
- Why they were separate before: the top plate prints face down (touch side on the bed),
  so it needs no supports and comes out smooth. Raised dots can't be printed on the side
  that lies on the bed.
- Now: 10 pillars (4.6 x 8.4 mm) rise from the case floor through cut-outs in the digits
  board and holes in the top plate. The sign is printed on each pillar's top, flush with
  the board. No extra parts, and a press goes straight to the floor.
- Costs (assumed, check on the first print):
  - Height tolerance of about +/-0.3 mm between the sign and the plate, from stacking
    printed parts and the board thickness. The domes are 0.7 mm tall, so they still stand
    out.
  - The domes need fine layers at the top of the case print (variable layer height).
  - A broken sign dome means reprinting a case half (about 60 g, a few hours), not a
    small tile.
  - The digits circuit board needs 10 cut-outs (free on a PCB order).
- Rejected: printing the plate face up (it would need supports under almost all of it),
  and a separate top sheet glued to a rib frame (glue joint that can peel, more parts).

**Flaws found in my own v1 controls while answering your question about them:**
- **F1 (safety): the old push-on slide knob was a choking risk.** It sat on top of the
  switch lever, stood 4.5 mm above the board and could be pulled off. **Fix:** a captive
  slider cap with a flange under the plate, like the keys. It stands 0.8 mm proud, and a
  hard press lands on the switch's steel frame, not its thin lever.
- **F2: the power switch, volume wheel, USB-C charger, jack and the two modules had no
  holders, and were not in the clash check.** A screw tower sat exactly where the volume
  wheel goes, and the USB-C port hit the mode-switch holder. **Fix:** placeholder blocks
  for every bought part, now in the clash check (0 overlaps at rest), printed holders for
  the charger, jack and volume pot, a controls board for the sliders, the microcontroller
  and the DFPlayer, and the conflicting tower moved.
- **F3: the splice bars were not in the clash check.** Now they are.

**Power slider moved back to the top row** (your original layout), inside a groove ring.
- Why: the edge switch needed its own holder and wiring, while three sliders on one small
  board are simpler to build and easier to explain to a child.
- Cost: it is easier to bump than an edge switch. A press from above lands on the switch
  frame, and sliding it needs a sideways push over 2 mm. If testing shows children turning
  it off by accident, move it back to the edge.
- These slide switches are rated about 0.2-0.5 A in listings, so the power slider must
  switch a small MOSFET, not the full battery current.

**Still rough:** the volume-pot holder (the pot's body size isn't published), and the
microcontroller choice. The clash check covers parts at rest, not keys and caps mid-press.

---

## 1. Findings that would have hurt us later

### Critical: must change before anything is built

**C1. The latching learning keys cannot fit a 10-15 mm board.** (Verified, stress test 1)
- The 8.5 mm self-locking switches are 13.5 mm tall without pins
  ([listing](https://www.amazon.com/IIVVERR-8-5mmx8-5mm-Self-locking-autoblocante-Restablecimiento/dp/B07XNXBSCD)).
  The case would be about 18.4 mm thick, and about 20.6 mm to the tops of the dots.
- The smallest common latching switch (5.8 mm) is 9.5 mm tall
  ([listing](https://www.amazon.com/Uxcell-a14061000ux0405-Self-Locking-Button-Switch/dp/B00O9YQC6O)),
  which gives about 14.4 mm. That is at the edge of the limit, with no room for error.
- 6 x 6 mm momentary tactile switches come in heights from 2.5 to 5.0 mm
  ([Same Sky TS06](https://static6.arrow.com/aropdfconversion/f08929423c427ad9d4960b7ee83dc9255dbdc683/ts06.pdf)).
  With them, the case is about 12 mm.
- The latch no longer teaches anything, because since fix 5 the board speaks on every press.
  It only adds thickness and cost, and it leaves keys stuck flush so the child can't feel them.
- **Change:** the 36 learning keys and CHECK use momentary 6 x 6 mm tactile switches.
  Latching (5.8 mm) switches stay only on the 6 practice dots, where up or down is the
  whole point.
- **This overrides your push-on/push-off keys.** If you want them back, the board grows to
  about 15 mm and the keys cost more.

**C2. Don't use a salvaged or replacement smartphone battery.** (Partly verified)
- Phone batteries are made for one phone's charging chip and connector. Salvaged cells
  have unknown health.
- Lithium cells and packs sold in India must be BIS-registered under IS 16046
  ([MeitY notice](https://www.meity.gov.in/static/uploads/2026/02/9745aa06e6bb3b15a2b32bcbe75c41de.pdf)).
  Buy a new, BIS-registered LiPo pouch cell with a built-in protection board.
- Design: the target cell is about 5 x 40 x 60 mm (roughly 1000-1200 mAh, assumed).
  - The bay gives 1.5 mm of extra height. Swelling guidance varies from 1-3% to 5-10%
    ([Stockwell](https://www.stockwell.com/blog/designing-battery-pad-for-li-ion-pouch/)).
  - The cell sits in its own walled bay under a rigid printed cover, never under a key.
  - The charger must cut off on temperature (an NTC thermistor on the cell) and charge at
    0.5 A or less.
  - Most Li-ion cells are specified to charge only between 0 and 45 °C (assumed; check the
    cell's datasheet). Indian classrooms can pass 40 °C.

**C3. PLA will warp in an Indian summer.** (Verified)
- PLA softens at 55-60 °C. PETG softens at 80-85 °C
  ([All3DP](https://all3dp.com/2/pla-petg-glass-transition-temperature-3d-printing/)).
- A school bag in the sun or a closed car can pass 60 °C.
- **Change:** print every final part in PETG. Use PLA only for test fits.

**C4. The top plate would bend under a child's hand.** (Computed, stress test 2; pessimistic)
- A 2 mm PETG plate spanning 38 mm sags about 2.9 mm under a 50 N lean (assumed load).
  The keys would jam and the PCB would flex until solder joints crack.
- **Change:** the top plate prints face down with ribs on its underside. The ribs rest on
  the PCBs between every pair of keys, so no span is longer than one key gap (under 25 mm,
  about 0.8 mm in the same pessimistic case). Screws from below clamp each PCB between a
  floor post and a plate tower, and extra posts hold the PCBs up between the screws.
- *v2: the separate frame now does this job, and the top sheet is a flat plate (section 0).*

**C5. Practice mode can get stuck.** (Logic review)
- The board waits for all six dots to be down. If a dot switch fails, or the child leaves
  one up and can't find it, the board waits forever.
- **Change:** holding CHECK for 2 seconds skips the question. After 20 seconds the board
  says which dots are still up.

### Major: fix in this version

**M1. Corrections can be far too long.** (Computed, stress test 6)
- I checked all 1,638 target-and-answer pairs. Every correction list is right, but the
  longest is 9 spoken parts ("You made z. Raise 2, raise 4, lower 1, lower 3 ...").
  A six-year-old will not follow that.
- **Change:** never give more than 2 corrections. Above 2, say "Not quite. b is dots 1 and 2"
  and let the child start again.

**M2. Mirror-image mistakes need their own hint.** (Computed, stress test 5)
- d/f, e/i, h/j and r/w are mirror images of each other. Children who learned on a slate
  (which writes mirrored) will make exactly these mistakes.
- **Change:** when the answer is the mirror of the target, say "That's f, the mirror of d.
  Swap left and right."

**M3. Keys may fire while the child is only reading them.** (I don't know the forces)
- I could not find a reliable figure for how hard children press when reading Braille.
  One study says beginners press firmly and unevenly
  ([Tohoku J. Exp. Med.](https://www.jstage.jst.go.jp/article/tjem1920/123/3/123_3_221/_pdf/-char/en)).
- **Change:** use the stiffest common tactile switch (260 gf, about 2.5 N), and only speak
  after a press of at least 80 ms. Then test with real children and adjust.

**M4. Ten talking boards in one classroom is noise.**
- **Change:** add a 3.5 mm headphone jack. The DFPlayer has line outputs for it.
- *v2: deferred. The jack as drawn could not silence the speaker (section 0). Volume
  buttons let a teacher turn boards down in the meantime.*

**M5. Battery life and flat batteries.** (Partly assumed, stress test 4)
- A 1000-1500 mAh cell gives roughly 10-19 hours of use. Only the DFPlayer's 20 mA
  standby current is from a manual; the other currents are my estimates.
- A board left on in a bag goes flat in about a day.
- **Change:** auto power-off after 5 minutes with no presses, a spoken low-battery warning,
  and a real power switch that disconnects the battery.

**M6. The board is bigger than most printer beds.**
- 277 mm is wider than common 220-256 mm beds.
- **Change:** the case and top print in two halves that join under the top plate. With a
  bed of 280 mm or more, they print in one piece (one setting in the CAD).

**M7. Printed dots are the weakest touch detail.** (Computed, stress test 3)
- A 1.5 mm dome shears off at about 18-35 N, depending on layer bonding (assumed strength).
  A determined fingernail might manage that, and a broken dot is a small loose part.
- **Change:** print the keys top-up at 0.08-0.12 mm layers, and do the fingernail test on
  the first prints.
- **Fallback:** "raster Braille", meaning 1.5 mm balls pressed into holes. This is how
  signs are made ([Accent Raster](https://www.jpplus.com/accent/raster)). The CAD has
  this as an option. Use stainless steel balls set in glue, never loose.

**M8. The board is bigger in scope than the PCB budget.** (I don't know the cost)
- One 270 mm PCB is expensive to make, and I haven't priced it.
- **Change:** three smaller boards (letters, digits, practice and controls) joined by
  ribbon cables. Price these before ordering anything.

**M9. English-only may not match what schools teach first.** (I don't know the numbers)
- Indian schools teach Bharati Braille for regional scripts
  ([PIB](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2026/jan/doc202614750901.pdf)).
  Many children may learn Hindi or regional Braille before English.
- This is not a CAD problem, but ask two schools before building more than a few boards.

**M10. Dirt and water.**
- 43 moving parts means 43 gaps. The board is not water-resistant, and a leaking water
  bottle in a school bag will kill it.
- **Change:** conformal coating on the PCBs, and the battery in its own walled bay under a
  cover (v2: under the frame's slab). The bay is not sealed, and the CAD has no drain holes yet. Decide on drain holes
  after pouring a cup of water on a test board.

### Minor

- **m1. Braille labels don't help beginners.** The child is still learning Braille. Slider
  positions are marked with 1, 2 or 3 small dimples, and every switch change is spoken.
  (The plate prints face down, so marks on it are dimples, not bumps.)
  *v2: the marks are now raised bars on the top sheet.*
- **m2. Power switch placement.** v1 put it in the left edge so it couldn't be knocked
  off. v1.1 moved it back to the top row inside a groove ring (see section 0).
- **m3. Volume is a thumb wheel in the right edge.** A top knob would add height.
  *v2: replaced by two volume buttons in the top row.*
- **m4. The microSD card is inside the case**, so it can't be lost or swapped by children.
- **m5. Every outside edge is rounded to at least 1 mm, and no screw heads show on the top.**
- **m6. Child-safety rules.** Toys in India need BIS certification under the Toys Quality
  Control Order (IS 9873, and IS 15644 for electric toys)
  ([BIS](https://www.bis.gov.in/wp-content/uploads/2020/07/Safety_of_toys.pdf)).
  I don't know whether BIS would treat Sparsh as a toy or an educational aid. It only
  matters if you sell or distribute it widely, but find out before you do. In any case,
  the keys must not come out (the flange) and the dots must not break off (M7).

---

## 2. Simulated reviewers (my reasoning, not real feedback)

**Braille teacher, rural government school**
- "Real-size dots on keys, a big cell for forming letters: good, that is how I teach."
- "Don't make it chatter. If it talks every time a finger slides across, I'll switch it off."
- "My children learn Hindi Braille first. English is the second script." (see M9)
- "I need headphones for ten children in one room." (M4)

**Blind child, about 7 (imagined)**
- Will press hard, press several keys at once, and pick at anything that sticks out.
- Will not know which way up the board is unless it's obvious. (The cut corners and the
  ridge between letters and digits do this.)
- Will lose interest if the board talks too much. (M1)

**Parent**
- "How do I charge it, and is it safe overnight?" Needs the temperature cut-off and a
  normal USB-C phone charger. (C2)
- "What happens when it breaks?" Needs parts that can be reprinted and screws, not glue.

**School head or NGO buyer**
- "What does it cost per child, and what does it do that Annie doesn't?" The honest answer
  today is price and offline use. Neither is proven until a board is priced and built.
- "Who fixes it?" A local repair shop needs standard parts. This design uses them
  (tactile switches, a DFPlayer, a USB-C charger module).

**Small-town repair technician**
- "One giant PCB is a nightmare. Three small boards with plugs, I can fix." (M8)
- "Label every connector and leave the switches through-hole."

**Product-safety engineer**
- Battery: cell certification, protection, temperature cut-off, mechanical protection. (C2)
- Small parts: keys, caps, dots. The flange must survive a hard pull. I computed about
  770 N in shear for the v1 flange, and about 440 N for the thinner v2 flange (stress test
  4, assumed strength of printed PETG), so the key itself is not the weak point. The dots
  are. (M7)
- Heat: PLA is out. (C3)

**3D-printing and manufacturing engineer**
- "Keep every part flat-bottomed and support-free." The final parts follow this.
- "36 keys and 6 caps is about 5 hours of printing per board (assumed). Fine for 10 boards,
  not for 1,000. Injection moulding is the step after a pilot."
- "Print the touch surfaces at fine layers, and use ironing on the top plate."

---

## 3. What changed, concept to v2

| Area | Concept | v2 |
|---|---|---|
| Footprint | 290 x 180 mm | 277 x 161 mm (8 mm padding, spacing unchanged) |
| Thickness | about 30 mm | 12.5 mm case; tops of the key dots at 14.2 mm |
| Learning keys | latching 8.5 mm switches | momentary 6 x 6 x 4.3 mm tactile switches, 260 gf |
| Practice dots | latching 8.5 mm | latching 5.8 mm, 7.3 mm tall (PB-22E60 type); a raised dot is 1.0 mm proud |
| CHECK | tactile switch | same 6 x 6 mm switch, 20 mm dished cap |
| Number sign | on each digit key | 4 dots printed on the top sheet (v1: separate tile; v1.1: pillars from the case) |
| Structure | plate on walls | flat top sheet (printed face up) on a frame (printed upside down) that rests on the boards; screws from below |
| Material | PLA | PETG for every printed part |
| Battery | unspecified | BIS-registered LiPo 504060 with protection board, in a walled bay under the frame's slab; 0.5 A charging, 0-45 °C only |
| Brain | not chosen | Raspberry Pi Pico (24 of 26 pins used) |
| Printing | one 290 mm part | two halves (largest part 161 mm), or one piece on beds of 280 x 165 mm or more |
| Audio | speaker | speaker only; headphone jack deferred |
| Power | top slide switch | captive slider in the top row inside a raised ring, switching a MOSFET; sleep after 5 minutes |
| Volume | top knob | two buttons: raised bar = quieter, raised cross = louder |
| Feedback logic | full correction lists | at most 2 corrections, mirror hints, long CHECK press skips |

## 4. Still unknown (must be measured, tested or decided)

1. The real parts you buy: latching switch, tactile switches, slide switches, speaker,
   charger and battery sizes (README, "Still to measure").
2. Whether printed dots pass the fingernail test, or the steel-ball option is needed (M7).
3. How smooth the face-up top sheet comes out, and whether ironing helps (W4).
4. Braille reading force for young children: test 160 gf and 260 gf switches (M3).
5. Practice-dot switch life in real use (W1).
6. The circuit-board layout (W2), its cost, and the total cost per board (W7).
7. How digits are practised in the single cell (W6).
8. Which Braille script the target schools teach first (M9).
9. Your approval of the cut corner on the keys, the pop-up practice dots and CHECK.
