# Sparsh design review (December 2026)

This is a deliberately harsh review of the concept as it stood after the key-piece photos,
plus your two new requirements: a slightly smaller footprint and a 10-15 mm thick board
with a thin rechargeable battery.

How to read it:
- **Verified** means I checked a datasheet, listing or standard, or computed it in
  `stress_tests.py` (in this folder; run `python stress_tests.py`).
- **Assumed** means my estimate. It must be measured on a real part or prototype.
- **I don't know** means I could not find a reliable answer.
- The "reviewer" sections are my simulation of how those people would react. They are not
  real feedback. Only a printed prototype in front of blind children and a Braille teacher
  gives real feedback.

---

## 0. Update v1.1: number signs and controls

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
  cover. The bay is not sealed, and the CAD has no drain holes yet. Decide on drain holes
  after pouring a cup of water on a test board.

### Minor

- **m1. Braille labels don't help beginners.** The child is still learning Braille. Slider
  positions are marked with 1, 2 or 3 small dimples, and every switch change is spoken.
  (The plate prints face down, so marks on it are dimples, not bumps.)
- **m2. Power switch placement.** v1 put it in the left edge so it couldn't be knocked
  off. v1.1 moved it back to the top row inside a groove ring (see section 0).
- **m3. Volume is a thumb wheel in the right edge.** A top knob would add height.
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
  770 N in shear for the flange (stress test 3, assumed strength of printed PETG), so the
  key itself is not the weak point. The dots are. (M7)
- Heat: PLA is out. (C3)

**3D-printing and manufacturing engineer**
- "Keep every part flat-bottomed and support-free." The final parts follow this.
- "36 keys and 6 caps is about 5 hours of printing per board (assumed). Fine for 10 boards,
  not for 1,000. Injection moulding is the step after a pilot."
- "Print the touch surfaces at fine layers, and use ironing on the top plate."

---

## 3. What changed in the final design

| Area | Before | Final |
|---|---|---|
| Footprint | 290 x 180 mm | 277 x 161 mm (8 mm padding, spacing unchanged) |
| Thickness | about 30 mm | 12.5 mm case; tops of the keys' dots at 14.2 mm |
| Learning keys | latching 8.5 mm switches | momentary 6 x 6 mm tactile switches, 260 gf |
| Practice dots | latching 8.5 mm | latching 5.8 mm, on their own small PCB |
| CHECK | tactile switch | same, 6 x 6 mm, large dished cap |
| Material | PLA | PETG for all final parts |
| Battery | unspecified | new BIS-registered LiPo pouch about 5 x 40 x 60 mm, own bay and cover |
| Structure | plate on walls | plate ribs rest on the PCBs between every key; screws from below |
| Printing | one 290 mm part | two halves, or one piece on beds of 280 mm or more |
| Audio | speaker only | speaker plus a 3.5 mm headphone jack |
| Power | top slide switch | v1: recessed edge switch. v1.1: captive slider in the top row, groove ring, auto-off after 5 minutes |
| Volume | top knob | edge thumb wheel |
| Number sign | on each digit key | v1: separate tile. v1.1: printed on pillars of the bottom case, flush with the surface |
| Feedback logic | full correction lists | at most 2 corrections, mirror hints, skip with a long CHECK press |

## 4. Still unknown (must be measured or decided by you)

1. The real 5.8 mm latching switch: its latch drop, stem shape and stem size.
2. Your printer's bed size.
3. Braille reading force for young children. Test with 160 gf and 260 gf switches.
4. Whether printed domes pass the fingernail test, or the raster-ball option is needed.
5. PCB cost for four boards.
6. Which Braille script the target schools teach first.
7. The real slide switches, volume pot, charger module and jack (holder sizes).
8. Which microcontroller board to use.
