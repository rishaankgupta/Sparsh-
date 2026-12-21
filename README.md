# Sparsh

**A talking Braille practice board for blind and low-vision children.** A child presses a
key and hears the letter on it, or forms a letter in a six-dot practice cell and is told
what to fix. It works alone: no teacher, phone, app or internet is needed.

![Sparsh, rendered from the CAD model](cad/out/preview/cad_assembled.png)

**Status: design v2.2.** The CAD is complete and passes every automated check (60 passed,
0 failed, 4 open warnings). No board has been printed, wired or tested with children yet,
and the circuit boards and firmware are still to be designed.

## What it does

- **Learn:** 36 keys (26 letters, 10 digits) carry real-size Braille. Press one and hear it.
- **Practice:** the board says "make b". The child raises dots in a jumbo cell, presses
  CHECK, and gets at most two short corrections, or a mirror hint for d/f, e/i, h/j and r/w.
- **Found by touch:** sliders with raised position bars for power, mode and practice set;
  volume buttons, headphone jack and USB-C in the right edge; a cut corner that always
  marks dot 1.
- **Built for children and schools:** captive keys and caps, a PETG case that survives
  heat, a protected battery under a solid slab, headphones that silence the speaker.
- **Low cost and repairable:** about ₹2,230-3,680 of parts per board (estimate; target
  ₹2,000-3,000), all sold in India, assembled with screws.

## Repository

| Path | Contents |
|---|---|
| `cad/` | Parametric CAD (`sparsh_cad.py`), preview renderer (`render_cad.py`), logo outline and fonts |
| `cad/out/stl/`, `cad/out/onepiece/stl/` | Print files: in halves (180 x 180 mm beds) or one piece (about 280 x 165 mm beds) |
| `cad/out/step/` | STEP files and a full assembly, for editing in other CAD tools |
| `cad/out/preview/` | Renders, cross-sections, the printed-parts sheet and two user guides |
| `bom/sparsh_bom.csv` | Bill of materials with specifications, prices and sources |
| `tests/stress_tests.py` | Automated design checks: heights, clearances, flex, power, pins, printability |
| `tools/` | Generators for the logo outline and the application package |
| `docs/` | Design review, engineering notes, and the early concept work (`docs/history/`) |
| `application_package/` | Ready-to-submit documents: brief, slides, budget, BOM, CAD, architecture, build guide, pilot plan, research, risks, tests |

## Quick start

**Look at the design:** open the images in `cad/out/preview/`, or start with
[`application_package/01_PROJECT_BRIEF.pdf`](application_package/01_PROJECT_BRIEF.pdf).

**Print and build a board:** follow
[`application_package/07_BUILD_AND_ASSEMBLY_GUIDE.pdf`](application_package/07_BUILD_AND_ASSEMBLY_GUIDE.pdf).
Measure the parts you buy first: if a size differs, change its constant in
`cad/sparsh_cad.py` and rebuild.

**Rebuild after a change** (Python 3.10 or newer):

```
pip install -r requirements.txt
make cad        # CAD, print files, clash check, sections (about 4 minutes)
make previews   # pictures
make test       # design checks (needs only Python)
make package    # application package
```

`make all` runs all four. `make test` also runs on every push (GitHub Actions).

## Documentation

- [Application package](application_package/README.md): everything needed to apply for
  funding or a pilot, generated from the design data.
- [Design review](docs/DESIGN_REVIEW.md): a deliberately harsh review of every version,
  with verified and assumed facts kept apart.
- [Engineering notes](docs/ENGINEERING_NOTES.md): parts, printing, assembly, firmware
  rules and open measurements in one place.
- [Changelog](CHANGELOG.md).

## Safety

Adults build and repair Sparsh; children only use finished, checked boards. Use only a
new, BIS-registered LiPo cell with a protection board, never a salvaged phone battery.
See [`application_package/10_RISK_AND_SAFETY_REGISTER.pdf`](application_package/10_RISK_AND_SAFETY_REGISTER.pdf).

## Licence

Copyright © 2026 Rishaank Gupta. All rights reserved; see [LICENSE](LICENSE). The Nunito
font in `cad/fonts/` is under the SIL Open Font License.

## Contact

Rishaank Gupta · site.rishaank@gmail.com
