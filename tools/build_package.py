#!/usr/bin/env python3
"""
Builds the Sparsh application package (application_package/) from the design data:
the BOM (bom/sparsh_bom.csv), the CAD constants and outputs (cad/), the stress tests
(tests/stress_tests.py) and the design review (docs/DESIGN_REVIEW.md).

    pip install -r requirements.txt
    python tools/build_package.py

Every number in the documents comes from those sources, so re-run this after any change.
"""
import csv
import json
import os
import shutil
import subprocess
import sys
import tempfile
import types

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from reportlab.platypus import PageBreak, Paragraph, Spacer, Table, TableStyle

import doclib as D

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAD = os.path.join(ROOT, "cad")
PRE = os.path.join(CAD, "out", "preview")
PKG = os.path.join(ROOT, "application_package")
EVID = os.path.join(PKG, "SUPPORTING_EVIDENCE")
sys.path.insert(0, CAD)
sys.modules.setdefault("cadquery", types.ModuleType("cadquery"))
import sparsh_cad as C  # noqa: E402

META = dict(version="2.2", date="December 2026", author="Rishaank Gupta",
            email="site.rishaank@gmail.com", repo="github.com/rishaankgupta/Sparsh-",
            status="Status: design stage. CAD complete and checked; not yet built or tested with children.",
            pat=C.PAT)
REPO_URL = "https://github.com/rishaankgupta/Sparsh-"
TMP = tempfile.mkdtemp()

SRC = {   # references used across the documents
    "who": ("WHO (2019), World report on vision: at least 2.2 billion people have a vision impairment.",
            "https://www.who.int/news/item/08-10-2019-who-launches-first-world-report-on-vision"),
    "npcb": ("Lok Sabha answer citing the National Blindness and Visual Impairment Survey 2015-19: "
             "blindness prevalence 0.36%, down from 1% in 2006-07.",
             "https://sansad.in/getFile/loksabhaquestions/annex/172/AU1940.pdf?source=pqals"),
    "ijo": ("Indian Journal of Ophthalmology (2020): 0.36% corresponds to over 47 lakh blind people in India.",
            "https://journals.lww.com/ijo/Fulltext/2020/68020/Maintaining_quality_in_community_eye_care___The.3.aspx"),
    "cost": ("The economic and social costs of visual impairment and blindness in India (LSHTM, 2022): "
             "INR 1,158 billion in 2019.",
             "https://researchonline.lshtm.ac.uk/id/eprint/4667967/1/The_economic_and_social_costs_of_visual_impairment.11.pdf"),
    "annie": ("Thinkerbell Labs, Annie: self-learning Braille device with voice-guided lessons and feedback.",
              "https://thinkerbelllabs.com/annie"),
    "anniefaq": ("Thinkerbell Labs FAQ: the company states students learn 39% faster with Annie.",
                 "https://www.thinkerbelllabs.com/faq"),
    "niti": ("NITI Aayog Frontier Tech story on Annie.",
             "https://frontiertech.niti.gov.in/story/reimagining-braille-education-a-self-learning-braille-tutor-empowers-visually-impaired-learners-through-ai-and-gamification/"),
    "taptilo": ("Taptilo (OHFA Tech): Braille display, magnetic Braille blocks, audio feedback and an app.",
                "https://www.sightandsound.co.uk/product/taptilo/"),
    "taptiloprice": ("California School for the Blind, assistive technology list: Taptilo US$900.",
                     "https://csb-cde.ca.gov/resources/whatsavailable/brailletactilegraphics.aspx"),
    "buzz": ("American Printing House, BrailleBuzz: instructional toy for ages 2-5.",
             "https://www.aph.org/product/braille-buzz/"),
    "cmu": ("Carnegie Mellon Braille Writing Tutor: electronic slate and stylus with audio feedback.",
            "https://www.ri.cmu.edu/project/braille-tutor/"),
    "cmuopen": ("CMU TechBridgeWorld released the tutor's specs and software (2010); first field test "
                "in Bangalore, 2006.",
                "https://www.ri.cmu.edu/news/2010/techbridgeworld-releases-specs-software-for-braille-writing-tutor"),
    "bana": ("Braille Authority of North America, Size and Spacing of Braille Characters.",
             "https://brailleauthority.org/size-and-spacing-braille-characters"),
    "ukaaf": ("UKAAF, Standard dimensions for the UK Braille cell (dot base 1.5 +/- 0.25 mm).",
              "https://www.ukaaf.org/wp-content/uploads/2020/03/Braille-Standard-Dimensions.pdf"),
    "meity": ("MeitY notice on BIS registration of lithium cells and batteries (IS 16046).",
              "https://www.meity.gov.in/static/uploads/2026/02/9745aa06e6bb3b15a2b32bcbe75c41de.pdf"),
    "bistoys": ("BIS, Safety of toys (IS 9873; IS 15644 for electric toys).",
                "https://www.bis.gov.in/wp-content/uploads/2020/07/Safety_of_toys.pdf"),
    "pib": ("PIB document mentioning Bharati Braille for Indian scripts.",
            "https://static.pib.gov.in/WriteReadData/specificdocs/documents/2026/jan/doc202614750901.pdf"),
    "petg": ("All3DP: glass transition of PLA (55-60 C) and PETG (80-85 C).",
             "https://all3dp.com/2/pla-petg-glass-transition-temperature-3d-printing/"),
    "pico": ("Raspberry Pi Pico datasheet (VSYS 1.8-5.5 V, DORMANT 0.8 mA).",
             "https://www.electrokit.com/upload/quick/9f/1b/f0f1_41018074-TDS.pdf"),
    "esp32": ("ESP32 power guide: an AMS1117 regulator alone draws about 5 mA.",
              "https://www.informaticait.it/img/guide/esp32-power-consumption-deep-sleep-battery-life.pdf"),
    "latch": ("PB-22E60 latching switch datasheet (lock travel 1.0 mm, 10,000 cycles).",
              "https://cdn.icstop.com/upload/pdfs/e4/38/e438e7887fdfa5bd7d12a16f96e0c1af.pdf"),
    "slide": ("C&K SS slide switch datasheet (0.3 A, 2 mm travel).",
              "https://media.distrelec.com/Web/Downloads/_t/ds/ss_eng_tds.pdf"),
    "pam": ("PAM8302A datasheet (2.0-5.5 V, 4 mA quiescent, 1 uA shutdown).",
            "https://www.mouser.com/datasheet/2/115/PAM8302A-247351.pdf"),
    "pj307": ("PJ-307 5-pin jack drawing (two switch contacts).",
              "https://cdn.hackaday.io/files/1813827760247488/JW-PJ-307-5_35mm-stereo-pcb-socket.pdf"),
    "apem": ("APEM PHAP5-10 right-angle tactile switch drawing.",
             "https://docs.rs-online.com/c018/A700000008823426.pdf"),
    "lipo": ("FP Battery 504060 1400 mAh LiPo specification (0.5 C charge, 0-45 C).",
             "https://www.fpbattery.com/wp-content/uploads/2024/04/fpbattery-504060-3.7V-1400mAh-Lithium-Polymer-Battery-Specification.pdf"),
    "ts06": ("Same Sky TS06 tactile switch datasheet (travel, life by force).",
             "https://static6.arrow.com/aropdfconversion/f08929423c427ad9d4960b7ee83dc9255dbdc683/ts06.pdf"),
    "force": ("Tohoku J. Exp. Med.: reading pressure of Braille readers.",
              "https://www.jstage.jst.go.jp/article/tjem1920/123/3/123_3_221/_pdf/-char/en"),
    "swell": ("Stockwell: designing a pad for a swelling Li-ion pouch cell.",
              "https://www.stockwell.com/blog/designing-battery-pad-for-li-ion-pouch/"),
}


def ref(key):
    t, u = SRC[key]
    return f'{t} <a href="{u}" color="#1F5FAD">{u}</a>'


# ===================================================================== data
def load_bom():
    rows = list(csv.DictReader(open(os.path.join(ROOT, "bom", "sparsh_bom.csv"), encoding="utf-8")))
    for r in rows:
        r["qty"] = float(r["qty_per_board"])
        r["lo"] = float(r["unit_price_inr_low"])
        r["hi"] = float(r["unit_price_inr_high"])
    return rows


BOM = load_bom()
PER_LO = sum(r["qty"] * r["lo"] for r in BOM)
PER_HI = sum(r["qty"] * r["hi"] for r in BOM)
LISTED_LO = sum(r["qty"] * r["lo"] for r in BOM if r["price_status"] != "estimate")
LISTED_HI = sum(r["qty"] * r["hi"] for r in BOM if r["price_status"] != "estimate")

PROJECT = [   # section, item, qty, unit low, unit high, basis
    ("Prototypes", "Prototype boards (all parts for one board each)", 3, PER_LO, PER_HI, "Per-board cost sheet"),
    ("Prototypes", "First circuit-board order: set-up, shipping and duty", 1, 4000, 8000, "estimate"),
    ("Prototypes", "Test prints and failed prints (PETG)", 1, 800, 1500, "estimate"),
    ("Tools", "Soldering station (skip if available)", 1, 1500, 3500, "estimate"),
    ("Tools", "Multimeter", 1, 600, 1500, "estimate"),
    ("Tools", "Sound level meter, for the headphone safety test", 1, 1500, 3000, "estimate"),
    ("Tools", "Solder, flux, wire, heat-shrink", 1, 500, 1000, "estimate"),
    ("Content", "Voice recording: letters, digits, phrases, hints", 1, 0, 5000, "own recording up to a studio voice"),
    ("Pilot", "Pilot boards", 10, PER_LO, PER_HI, "Per-board cost sheet"),
    ("Pilot", "Children's volume-limited headphones", 10, 500, 1000, "estimate"),
    ("Pilot", "Spare parts: switches, 2 batteries", 1, 1000, 2000, "estimate"),
    ("Pilot", "Travel and logistics for about 8 school visits", 1, 3000, 6000, "estimate"),
    ("Pilot", "Consent forms in print, large print and Braille", 1, 500, 1500, "estimate"),
]
CONTINGENCY = 0.15
SUB_LO = sum(q * lo for _, _, q, lo, _, _ in PROJECT)
SUB_HI = sum(q * hi for _, _, q, _, hi, _ in PROJECT)
TOT_LO, TOT_HI = SUB_LO * (1 + CONTINGENCY), SUB_HI * (1 + CONTINGENCY)


def inr(x):
    return f"₹{x:,.0f}"


def rng(a, b, step=10):
    return f"{inr(round(a / step) * step)} - {inr(round(b / step) * step)}"


def run_tests():
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tests", "stress_tests.py")],
                       capture_output=True, text=True)
    return r.stdout, r.returncode


TEST_OUT, TEST_RC = run_tests()
N_PASS = TEST_OUT.count("  PASS  ")
N_FAIL = TEST_OUT.count("  FAIL  ")
WARNS = [ln.split("WARN  ", 1)[1] for ln in TEST_OUT.splitlines() if "  WARN  " in ln]
CLASH = json.load(open(os.path.join(CAD, "out", "clash_report.json")))
PARTS = json.load(open(os.path.join(CAD, "out", "parts.json")))

PATH_IMG = {k: os.path.join(PRE, f"{k}.png") for k in
            ("cad_assembled", "cad_exploded", "cad_sections", "cad_printed_parts",
             "guide_controls", "guide_inside")}
D.register_fonts(os.path.join(CAD, "fonts"))
S = D.make_styles()
DIAG = {k: os.path.join(TMP, f"{k}.png") for k in ("block", "state", "gantt")}
D.block_diagram(DIAG["block"])
D.state_diagram(DIAG["state"])
TASKS = [("Test prints: keys, number sign, logo; touch tests with a Braille teacher", 1, 2, "test"),
         ("Order parts; check sizes against the CAD", 1, 2, "build"),
         ("Circuit-board design and first order", 1, 3, "build"),
         ("Firmware v0 and voice recordings", 2, 4, "build"),
         ("Build 3 prototypes", 3, 4, "build"),
         ("Lab tests: quality checks, battery, headphone level, drop, spill", 3, 5, "test"),
         ("School permission, consent and safeguarding plan", 3, 5, "pilot"),
         ("Revise the design (v3); build 10 pilot boards", 4, 6, "build"),
         ("Pilot in 1-2 schools (6 weeks)", 5, 7, "pilot"),
         ("Analysis, report and next version", 7, 8, "report")]
D.gantt(DIAG["gantt"], TASKS, 7)


# ===================================================================== helpers
def new_doc(fn, number, title, subtitle, kind="report", sub=None):
    folder = EVID if sub == "evidence" else PKG
    doc = D.Doc(os.path.join(folder, fn), number, title, subtitle, META, kind)
    return doc, D.Blocks(S if kind != "slides" else D.make_styles(1.42), doc.width)


def facts_table(B):
    return B.table([
        ["What", "A talking Braille practice board: 36 letter and digit keys, a 6-dot practice cell, voice feedback"],
        ["For", "Blind and low-vision children starting Braille (about 6-10 years), at school or at home"],
        ["Works", "Fully offline: no internet, phone, app or helper needed"],
        ["Size", f"{C.BOARD_W:.0f} x {C.BOARD_H:.0f} x {C.CASE_TOP} mm, about the size of a school notebook"],
        ["Power", "Rechargeable LiPo with protection; normal USB-C phone charger; 11-14 hours of use (estimate)"],
        ["Materials", "3D-printed PETG case and keys; common electronic parts sold in India"],
        ["Cost", f"{rng(PER_LO, PER_HI)} per board (estimate from the BOM; target ₹2,000-3,000)"],
        ["Status", "Design complete in CAD and checked by automated tests; not yet built"],
    ], [1, 5], header=False)


def refs_section(B, keys):
    out = [B.h1("Sources")]
    out += [Paragraph(ref(k), S["small"], bulletText=f"[{i}]") for i, k in enumerate(keys, 1)]
    return out


# ===================================================================== 01 brief
def doc_brief():
    doc, B = new_doc("01_PROJECT_BRIEF.pdf", "01", "Project brief",
                     "What Sparsh is, why it matters, where it stands and what it needs")
    st = [B.h1("In one paragraph"),
          B.p("Sparsh (\"touch\" in Hindi) is a talking Braille practice board for blind and low-vision "
              "children. A child presses a key and hears the letter or digit on it. In practice mode the "
              "board asks for a letter, the child forms it with six big dots, presses CHECK, and hears what "
              "to fix. It works alone: no teacher, phone, app or internet is needed. It runs on a "
              "rechargeable battery and is built from 3D-printed parts and common electronic parts sold in "
              "India, so a local workshop can build and repair it."),
          facts_table(B),
          B.h1("The problem"),
          *B.bullets([
              "At least 2.2 billion people have a vision impairment [1]. In India, the national survey "
              "of 2015-19 found a blindness prevalence of 0.36% [2], which is over 47 lakh people [3].",
              "Braille literacy takes many hours of touch practice. In a classroom, a teacher checks the "
              "work. When a child practises alone with a slate or paper, nothing says which dot is wrong.",
              "Electronic Braille tutors exist, but they cost far more: Taptilo is listed at US$900 [4]. "
              "Other tutors need a computer, a tablet or an internet connection.",
              "I did not find a reliable count of blind school-age children in India, so I don't claim a "
              "number of users."]),
          B.h1("The solution"),
          B.img(PATH_IMG["cad_assembled"], max_h=210),
          B.caption("Sparsh, rendered from the CAD model. Orange: the number signs. Dark blue: the logo."),
          *B.bullets([
              "<b>Learn mode:</b> every key carries a real-size Braille letter or digit. Pressing it speaks "
              "the character.",
              "<b>Practice mode:</b> the board says \"make b\". The child presses dots in the practice cell "
              "(each press raises or lowers a dot) and presses CHECK. A right answer is praised. A wrong one "
              "gets at most two short corrections, or a mirror-image hint for d/f, e/i, h/j and r/w.",
              "<b>Controls by touch:</b> power, mode and practice-set sliders with raised position bars; "
              "volume buttons and a headphone jack in the right edge (plugging in silences the speaker).",
              "<b>Built for children:</b> every key and cap is captive, the battery sits under a solid "
              "slab, the case is PETG (PLA softens in an Indian summer), and the cut corner on the keys, "
              "the practice cell and the board always marks dot 1."]),
          B.h1("What makes it different"),
          *B.bullets([
              "Fully offline and self-contained, with no screen or app.",
              "A target price of ₹2,000-3,000 per board, a fraction of existing electronic tutors.",
              "Real-size Braille on the keys for reading, plus a jumbo cell for forming letters.",
              "Open, repairable build: standard parts, screws instead of glue, and the full CAD published "
              "in the project repository.",
              "The voice lives on a microSD card, so a teacher can change the voice or the language."]),
          B.h1("Where the project stands"),
          B.table([["Done", "Not done yet"],
                   [f"Full CAD of every printed part; 0 part clashes at rest and in motion; "
                    f"{N_PASS} automated checks passed, {N_FAIL} failed, {len(WARNS)} warnings",
                    "No board printed or assembled; circuit boards not designed; firmware not written"],
                   ["Parts chosen from datasheets; prices found for the main parts",
                    "Not tested with children or teachers; costs of several parts are estimates"]],
                  [1, 1]),
          B.h1("Cost and funding needed"),
          B.p(f"Per board: {rng(PER_LO, PER_HI)} (estimate). Of this, {rng(LISTED_LO, LISTED_HI)} comes from "
              "prices listed by Indian stores in December 2026; the rest are my estimates and need quotes. "
              f"To build 3 prototypes and run a 10-board pilot, the project needs about "
              f"<b>{rng(TOT_LO, TOT_HI, 100)}</b>, including 15% contingency "
              "(03_PROJECT_BUDGET.xlsx)."),
          B.h1("Plan"),
          B.img(DIAG["gantt"]),
          B.caption("Proposed timeline from the start of funding. Durations are estimates."),
          B.h1("Team and partners"),
          *B.bullets([f"<b>{META['author']}</b>: project lead; design, CAD and documentation.",
                      "Needed: a school for blind children to host the pilot, a Braille teacher as adviser, and "
                      "an electronics mentor to review the circuit boards. None is confirmed yet."]),
          B.h1("Contact"),
          B.p(f"{META['author']} · {META['email']} · <a href=\"{REPO_URL}\" color=\"#1F5FAD\">{META['repo']}</a>"),
          *refs_section(B, ["who", "npcb", "ijo", "taptiloprice"])]
    doc.build(st)


# ===================================================================== 02 slides
def doc_slides():
    doc, B = new_doc("02_PROJECT_PRESENTATION.pdf", "02", "Project presentation",
                     "Sparsh in 13 slides", kind="slides")
    T = D.make_styles(1.42)
    W = doc.width
    out = []

    def slide(title, left=None, img=None, split=0.48, img_h=392):
        out.append(Paragraph(title, T["title"]))
        if img and left:
            right = B.img(img, width=W * (1 - split) - 10, max_h=img_h)
            t = Table([[left, right]], colWidths=[W * split, W * (1 - split)])
            t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
            out.append(t)
        elif img:
            out.append(B.img(img, max_h=img_h + 12))
        else:
            out.extend(left)
        out.append(PageBreak())

    big = D.ParagraphStyle("big", parent=T["body"], leading=40)

    def big_numbers(items):
        cells = []
        for num, text in items:
            cells.append([Paragraph(f'<font name="Nunito-XBold" size="34" color="#214073">{num}</font>', big),
                          Paragraph(text, T["body"])])
        t = Table(cells, colWidths=[W * 0.32, W * 0.68])
        t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 16),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 18), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                               ("LINEBELOW", (0, 0), (-1, -2), 0.6, D.LINE)]))
        return [t]

    slide("Why Sparsh", big_numbers([
        ("2.2 billion", "people have a vision impairment (WHO, 2019)."),
        ("47 lakh", "blind people in India: prevalence 0.36% (national survey 2015-19)."),
        ("US$900", "list price of one electronic Braille tutor (Taptilo). A child practising alone with a "
                   "slate gets no feedback at all."),
    ]))
    slide("Meet Sparsh", [Paragraph(t, T["bullet"], bulletText="•") for t in [
        "A talking Braille practice board, about notebook size.",
        "36 keys with real-size Braille: press one and hear it.",
        "A big 6-dot cell to form letters, with spoken hints.",
        "Fully offline, battery powered, USB-C charging.",
        "Printed in PETG from published CAD, with parts sold in India."]],
        PATH_IMG["cad_assembled"], split=0.4)
    slide("How a child uses it", [Paragraph(t, T["bullet"], bulletText="•") for t in [
        "<b>Learn:</b> press a key, hear the letter.",
        "<b>Practice:</b> hear \"make b\", raise the dots, press CHECK, hear hints.",
        "Every control is found by touch: sliders with raised bars, volume buttons on the edge.",
        "Headphones silence the speaker, for a quiet classroom."]], PATH_IMG["guide_controls"], split=0.36)
    slide("Learn and practise", None, DIAG["state"])
    slide("Designed for small hands", [Paragraph(t, T["bullet"], bulletText="•") for t in [
        "Cut corner = dot 1 on every key, the practice cell and the board.",
        "Number signs printed beside each digit key: nothing to press.",
        "Keys and caps are captive: no small loose parts.",
        "Position marks are bars, never dots, so they aren't read as Braille.",
        "PETG case: PLA would soften in a hot classroom.",
        "Battery under a solid slab; charging only at 0-45 °C."]], PATH_IMG["cad_printed_parts"], split=0.45)
    slide("What's inside", [Paragraph(t, T["bullet"], bulletText="•") for t in [
        "Raspberry Pi Pico reads 39 buttons, 6 dots and 3 sliders.",
        "DFPlayer Mini plays voice clips from a microSD card.",
        "PAM8302 amplifier and a 28 mm speaker.",
        "A printed frame rests on the boards between all keys, so a leaning hand never presses a switch."]],
        PATH_IMG["guide_inside"], split=0.38)
    rows = [["", "What it does", "Price found", "Stage"],
            ["Sparsh", "Reading keys + jumbo cell for forming letters; offline", "target ₹2,000-3,000", "design"],
            ["Annie (Thinkerbell Labs)", "Self-learning device: reading, writing, typing; voice lessons", "not published", "product"],
            ["Taptilo (OHFA Tech)", "Braille display, magnetic blocks, audio, app", "US$900", "product"],
            ["BrailleBuzz (APH)", "Toy for ages 2-5; speaks dots and letters", "not checked", "product"],
            ["CMU Braille Writing Tutor", "Electronic slate + stylus; needs a computer", "open design", "research"]]
    slide("How it compares", [B.table(rows, [1.3, 2.6, 1.1, 0.8], k=1.3)])
    slide("What it costs", [B.table([["", "Per board"],
                                     ["Estimated total", rng(PER_LO, PER_HI)],
                                     ["From listed Indian prices", rng(LISTED_LO, LISTED_HI)],
                                     ["Target", "₹2,000 - ₹3,000"]], [1.6, 1]),
                            Spacer(1, 10),
                            Paragraph("The circuit boards, battery, voice player and amplifier are estimates. "
                                      "Quotes come after the boards are designed.", T["small"])])
    slide("Where it stands", [Paragraph(t, T["bullet"], bulletText="•") for t in [
        f"<b>Done:</b> full CAD; {N_PASS} automated checks pass, {N_FAIL} fail; 0 part clashes.",
        f"<b>{len(WARNS)} open warnings:</b> practice-switch wear, side-button push strength, headphone level.",
        "<b>Not done:</b> printing, circuit boards, firmware, tests with children.",
        "<b>Next:</b> test prints, 3 prototypes, lab tests, then a pilot."]])
    slide("Plan: prototype to pilot in 7 months", None, DIAG["gantt"], img_h=360)
    slide("What we need", [Paragraph(t, T["bullet"], bulletText="•") for t in [
        f"<b>Funding:</b> about {rng(TOT_LO, TOT_HI, 100)} for 3 prototypes and a 10-board pilot.",
        "<b>A partner school</b> for blind children to host the pilot.",
        "<b>A Braille teacher</b> as adviser, and an electronics mentor."]])
    slide("Thank you", [Paragraph(f"{META['author']}", T["h1"]),
                        Paragraph(f"{META['email']}", T["body"]),
                        Paragraph(f"<a href=\"{REPO_URL}\" color=\"#1F5FAD\">{META['repo']}</a>", T["body"]),
                        Spacer(1, 14),
                        Paragraph("Sources: WHO World report on vision (2019); Lok Sabha answer on the National "
                                  "Blindness and Visual Impairment Survey 2015-19; Indian Journal of Ophthalmology "
                                  "(2020); California School for the Blind AT list. Full links in "
                                  "SUPPORTING_EVIDENCE/09.", T["small"])])
    out.pop()          # no page break after the last slide
    doc.build(out)


# ===================================================================== 03 budget, 04 BOM
def write_budget():
    wb = Workbook()
    thin = Side(style="thin", color="C9D3E3")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    head_fill = PatternFill("solid", fgColor="214073")
    est_fill = PatternFill("solid", fgColor="FFF4E5")
    tot_fill = PatternFill("solid", fgColor="EEF2F8")
    money = '"₹"#,##0'

    def header(ws, cols, widths):
        ws.append(cols)
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[chr(64 + i)].width = w
            c = ws.cell(row=ws.max_row, column=i)
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = head_fill
            c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.freeze_panes = "A2"

    ws = wb.active
    ws.title = "Per-board cost"
    header(ws, ["ID", "Category", "Part", "Specification", "Qty", "Unit low", "Unit high", "Line low",
                "Line high", "Price status", "Source", "Notes"],
           [6, 12, 24, 40, 6, 10, 10, 11, 11, 16, 44, 44])
    for r in BOM:
        n = ws.max_row + 1
        ws.append([r["item_id"], r["category"], r["part"], r["specification"], r["qty"], r["lo"], r["hi"],
                   f"=E{n}*F{n}", f"=E{n}*G{n}", r["price_status"], r["source"], r["notes"]])
        for col in range(1, 13):
            c = ws.cell(row=n, column=col)
            c.border = border
            c.alignment = Alignment(wrap_text=True, vertical="top")
            if r["price_status"] == "estimate":
                c.fill = est_fill
        for col in (6, 7, 8, 9):
            ws.cell(row=n, column=col).number_format = money
    last = ws.max_row
    ws.append(["", "", "Total per board", "", "", "", "", f"=SUM(H2:H{last})", f"=SUM(I2:I{last})",
               "", "Orange rows are estimates that need quotes.", ""])
    tot_row = ws.max_row
    for col in range(1, 13):
        c = ws.cell(row=tot_row, column=col)
        c.font = Font(bold=True)
        c.fill = tot_fill
        c.border = border
    for col in (8, 9):
        ws.cell(row=tot_row, column=col).number_format = money

    wp = wb.create_sheet("Project budget")
    header(wp, ["Section", "Item", "Qty", "Unit low", "Unit high", "Total low", "Total high", "Basis"],
           [13, 48, 6, 12, 12, 13, 13, 34])
    for sec, item, q, lo, hi, basis in PROJECT:
        n = wp.max_row + 1
        if basis == "Per-board cost sheet":
            ulo, uhi = f"='Per-board cost'!H{tot_row}", f"='Per-board cost'!I{tot_row}"
        else:
            ulo, uhi = lo, hi
        wp.append([sec, item, q, ulo, uhi, f"=C{n}*D{n}", f"=C{n}*E{n}", basis])
        for col in range(1, 9):
            c = wp.cell(row=n, column=col)
            c.border = border
            c.alignment = Alignment(wrap_text=True, vertical="top")
            if basis.startswith("estimate") or basis.startswith("own"):
                c.fill = est_fill
        for col in (4, 5, 6, 7):
            wp.cell(row=n, column=col).number_format = money
    last = wp.max_row
    rows = [("Subtotal", f"=SUM(F2:F{last})", f"=SUM(G2:G{last})"),
            (f"Contingency {CONTINGENCY:.0%}", f"=F{last + 1}*{CONTINGENCY}", f"=G{last + 1}*{CONTINGENCY}"),
            ("Total requested", f"=F{last + 1}+F{last + 2}", f"=G{last + 1}+G{last + 2}")]
    for label, a, b in rows:
        wp.append(["", label, "", "", "", a, b, ""])
        n = wp.max_row
        for col in range(1, 9):
            c = wp.cell(row=n, column=col)
            c.font = Font(bold=True)
            c.fill = tot_fill
            c.border = border
        for col in (6, 7):
            wp.cell(row=n, column=col).number_format = money

    wa = wb.create_sheet("Assumptions")
    header(wa, ["Assumption or source"], [130])
    for t in ["Prices in Indian rupees, December 2026. 'listed price' = found on an Indian store listing; "
              "'estimate' = my estimate, not a quote; 'derived' = computed from a listed price.",
              "Per-board cost covers parts only: no labour, printer time, electricity or shipping of parts.",
              "Circuit boards are not designed yet; their cost is an estimate per set at about 10 sets.",
              "Filament: 0.41 kg if every part were printed solid (upper bound); about 0.25 kg with infill.",
              "Assumes access to a 3D printer. A printing service would add cost.",
              "The project budget covers 3 prototypes and a 10-board pilot in 1-2 schools over about 7 months.",
              "Sources for each listed price are in the 'Source' column of the Per-board cost sheet."]:
        wa.append([t])
        wa.cell(row=wa.max_row, column=1).alignment = Alignment(wrap_text=True)
    wb.save(os.path.join(PKG, "03_PROJECT_BUDGET.xlsx"))
    shutil.copy(os.path.join(ROOT, "bom", "sparsh_bom.csv"), os.path.join(PKG, "04_COMPONENT_BOM.csv"))


# ===================================================================== 05 CAD preview
def doc_cad():
    doc, B = new_doc("05_CAD_PREVIEW.pdf", "05", "CAD preview",
                     "Pictures of the design, rendered from the exported print files", kind="landscape")
    H = doc.height - 40
    st = []
    pages = [("cad_assembled", "Assembled board. Orange: the 10 number signs; dark blue: the logo (both printed on the top sheet; colours only in the picture)."),
             ("guide_controls", "The controls and how a child uses them."),
             ("cad_exploded", "Exploded view: case, boards, frame, top sheet, keys and caps. The volume buttons come out of the right edge."),
             ("guide_inside", "Inside the case, and the frame that rests on the boards."),
             ("cad_sections", "Cross-sections cut from the CAD model (all sizes in mm)."),
             ("cad_printed_parts", "Every printed part, in print orientation, with size and weight if printed solid.")]
    for i, (k, cap) in enumerate(pages):
        st += [B.img(PATH_IMG[k], max_h=H), B.caption(cap)]
        if i < len(pages) - 1:
            st.append(PageBreak())
    st.append(PageBreak())
    rows = [["Printed part", "Qty", "Size (mm)", "Grams if solid", "Print orientation"]]
    for name, d in PARTS.items():
        if name.startswith("key_") and name not in ("key_a", "key_k"):
            continue
        label = {"key_a": "key_a ... key_j (also digits)", "key_k": "key_k ... key_z"}.get(name, name)
        q = "2 each" if name == "key_a" else "1 each" if name == "key_k" else d["qty"]
        rows.append([label, q, " x ".join(str(v) for v in d["size_mm"]), d["grams_petg"], d["note"]])
    st += [B.h1("Key dimensions"),
           B.table([["Board", f"{C.BOARD_W:.0f} x {C.BOARD_H:.0f} x {C.CASE_TOP} mm; key dots reach {C.KEY_TOP + C.DOT_H:.1f} mm"],
                    ["Keys", f"{C.KEY_W:.0f} x {C.KEY_H:.0f} mm, {C.KEY_CUT} mm cut corner at dot 1; dots {2 * C.DOT_A:.1f} mm wide, {C.DOT_H} mm tall, {C.DOT_S} mm apart"],
                    ["Practice cell", f"6 dots {C.CAP_D:.0f} mm wide, {C.PRAC_PITCH:.0f} mm apart; raised dot {C.LATCH_DROP} mm proud; border with a {C.PRAC_CUT:.0f} mm cut corner"],
                    ["Right edge", f"headphone jack y = {C.JACK_Y:.0f} mm, quieter y = {C.SIDE_VOL[0][1]:.0f}, louder y = {C.SIDE_VOL[1][1]:.0f}, USB-C y = {C.CHG_Y} mm"],
                    ["Printing", "halves: largest part 161 mm (180 x 180 mm bed); one piece: bed of about 280 x 165 mm"]],
                   [1, 5], header=False),
           B.h1("Printed parts"), B.table(rows, [2.2, 0.6, 1.6, 1, 2])]
    doc.build(st)


# ===================================================================== 06 architecture
def doc_arch():
    doc, B = new_doc("06_SYSTEM_ARCHITECTURE.pdf", "06", "System architecture",
                     "Mechanical, electronic and firmware design, and the decisions behind them")
    pins = [["Function", "Pins", "Notes"],
            ["Key matrix 6 x 7 (36 keys, CHECK, 2 volume)", "13", "39 diodes; scanned rows and columns"],
            ["Practice dots", "6", "one per latching switch"],
            ["Mode + practice-set sliders", "1 (ADC)", "resistor ladder"],
            ["DFPlayer TX, BUSY", "2", "serial 9600 baud; BUSY = playing"],
            ["DFPlayer + amplifier power switch", "1", "MOSFET; off in sleep"],
            ["Charger status (CHRG)", "1", "\"charging\" can be spoken"],
            ["Headphone plug detect", "1", "caps the volume with headphones in"],
            ["Total", "25 of 26", "battery voltage uses the Pico's internal VSYS input"]]
    power = [["State", "Current (mA)", "Basis"],
             ["In use, speaking 15% of the time", "56", "Pico 12 (assumed) + DFPlayer 20 (datasheet) + amp 4 (datasheet) + playing"],
             ["In use, speaking 30% of the time", "75", "same, more speech"],
             ["Asleep", "0.82", "Pico DORMANT 0.8 mA (datasheet); audio rail off"],
             ["Battery life", "10.7-14.4 h in use; 41 days asleep", "800 mAh usable of a 1000 mAh cell (assumed)"]]
    layers = [["Layer (bottom to top)", "Height above the table (mm)", "Printed or bought"],
              ["Bottom case: floor, walls, posts, bay, cradles", f"0 - {C.CASE_TOP}", "printed, floor down"],
              ["Circuit boards (4)", f"{C.PCB_BOT} - {C.PCB_TOP}", "bought (to be designed)"],
              ["Switches on the boards", f"{C.PCB_TOP} - {C.PCB_TOP + C.TACT_H:.1f}", "bought"],
              ["Frame: blocks between keys, web, battery slab", f"{C.PCB_TOP} - {C.SHEET_UNDER}", "printed, upside down"],
              ["Top sheet with every raised mark", f"{C.SHEET_UNDER} - {C.CASE_TOP} (+0.5-0.7 marks)", "printed, face up"],
              ["Keys and caps (flanges under the sheet)", f"{C.KEY_BOTTOM:.2f} - {C.KEY_TOP + C.DOT_H:.1f}", "printed, top up"]]
    decisions = [["Decision", "Chosen", "Rejected, and why"],
                 ["Learning keys", "momentary 6 x 6 mm tactile, 260 gf", "latching keys: 13.5 mm tall switches make an 18 mm board"],
                 ["Practice dots", "latching 5.8 mm, 7.3 mm tall", "C&K PVB6 (100,000 cycles) is 12.5 mm tall"],
                 ["Brain", "Raspberry Pi Pico", "ESP32 boards: fewer free pins, ~5 mA regulator, Wi-Fi not needed"],
                 ["Number signs", "dots printed on the top sheet", "separate tiles; pillars from the case"],
                 ["Structure", "flat sheet on a printed frame", "ribbed plate printed face down (no raised marks possible)"],
                 ["Material", "PETG", "PLA softens at 55-60 °C"],
                 ["Volume", "two buttons in the right edge", "wheel (no drawing found); top buttons (user asked for the edge)"],
                 ["Headphones", "5-pin switched jack + separate amplifier", "plain jack: can't silence the bridged DFPlayer output"]]
    st = [B.h1("1. Overview"),
          B.p("Sparsh has three parts that work together: a printed mechanical stack that carries the "
              "keys and protects the electronics, four circuit boards with the switches, and firmware on a "
              "Raspberry Pi Pico that turns presses into speech."),
          B.img(DIAG["block"]), B.caption("Electrical block diagram. Orange: power. Dashed: status signals."),
          B.h1("2. Mechanical architecture"),
          B.table(layers, [2.6, 1.5, 1.3]),
          B.sp(),
          *B.bullets(["The frame rests on the boards between every key, and the boards rest on posts on the "
                      "floor. A hand leaning on the board pushes on the case, not on a switch.",
                      "About 30 M2 x 10 self-tapping screws go in from below, through the case, a board and the frame "
                      "into the top sheet. "
                      "No screw heads show on top.",
                      "Every key, cap and slider has a flange under the sheet; the volume buttons have one inside "
                      "the right wall. None can be pulled out.",
                      "Every part prints without supports. The default files split the sheet, frame and case "
                      "into halves for 180 x 180 mm beds; a one-piece set is included for big beds."]),
          B.img(PATH_IMG["cad_sections"], max_h=330), B.caption("Cross-sections from the CAD model."),
          B.h1("3. Electronics"),
          B.h2("Power"),
          *B.bullets(["LiPo 504060 cell with its own protection board, in a walled bay under the frame's slab.",
                      "TP4056 USB-C charger set to 0.5 A (the cell allows 0.5 C) with an NTC on the cell: "
                      "charging only between 0 and 45 °C.",
                      "The power slider drives a P-MOSFET, because slide switches are rated 0.3 A.",
                      "To do: a load-sharing circuit so the board can run while charging."]),
          B.h2("Inputs"),
          *B.bullets(["36 keys, CHECK and the 2 volume buttons share a 6 x 7 matrix with one diode per switch.",
                      "The 6 latching practice switches each have their own pin.",
                      "The mode and practice-set sliders form a resistor ladder on one analogue pin."]),
          B.h2("Audio"),
          *B.bullets(["DFPlayer Mini plays MP3 clips from a microSD card, on commands from the Pico.",
                      "Its line outputs feed the headphone jack through series resistors. While no plug is in, the "
                      "jack's tip contact passes the sound on to the PAM8302 amplifier and the speaker.",
                      "Plugging in opens that contact, so the speaker goes quiet mechanically. The ring contact "
                      "tells the Pico, which caps the volume.",
                      "The DFPlayer and the amplifier share one power rail, switched off in sleep."]),
          B.h2("Pin map (Raspberry Pi Pico)"), B.table(pins, [2.6, 0.8, 2.6]),
          B.h2("Power budget"), B.table(power, [2, 1.2, 3]),
          B.h1("4. Firmware"),
          B.img(DIAG["state"]), B.caption("Modes and states. The firmware is not written yet; this is its specification."),
          *B.bullets(["Speak a key only after it has been held 80 ms; speak the latest key only.",
                      "Practice: at most 2 corrections; mirror hints; CHECK held 2 s skips; after 20 s, say which "
                      "dots are up.",
                      "Digits: the board accepts the a-j pattern for a digit it asked for, and sometimes asks for "
                      "the number sign itself.",
                      "Sleep after 5 minutes; only CHECK wakes the board. Speak every slider change and low battery.",
                      "microSD layout (proposed): folder 01 = letters a-z (001-026.mp3), 02 = digits 0-9, "
                      "03 = phrases (\"make\", \"right\", \"try again\"), 04 = dot names and hints."]),
          B.h1("5. Design decisions"), B.table(decisions, [1.2, 1.9, 3]),
          B.h1("6. Open items"),
          *B.bullets(["Circuit boards: parts other than switches and modules must sit inside the frame's "
                      "openings, in the pocket at the controls board's right end, or underneath (at most 1.1 mm).",
                      "Cable connectors need notches in the frame once the board layout exists.",
                      "Sizes to measure on real parts: latching switch, side switches, jack, speaker, Pico and "
                      "DFPlayer heights (see 07, \"Before printing\")."])]
    doc.build(st)


# ===================================================================== 07 build guide
def doc_build():
    doc, B = new_doc("07_BUILD_AND_ASSEMBLY_GUIDE.pdf", "07", "Build and assembly guide",
                     "How to print, assemble and check a Sparsh board")
    prints = [["Part", "Qty", "Orientation", "Notes"],
              ["key_a ... key_j", "2 each", "top up", "the second set are the digit keys 1-9, 0"],
              ["key_k ... key_z", "1 each", "top up", ""],
              ["practice_cap", "6", "top up", ""],
              ["check_cap", "1", "top up", ""],
              ["volume_cap_quieter / _louder", "1 each", "flange down", "bar = quieter, cross = louder"],
              ["slider_cap", "3", "flange down", "power, mode, practice set"],
              ["top_sheet (halves or one piece)", "1 set", "face up", "fine layers for its top 1 mm"],
              ["frame (halves or one piece)", "1 set", "upside down", "as exported"],
              ["shell (halves or one piece)", "1 set", "floor down", ""],
              ["splice_bar", "2", "flat", "halves only"]]
    qa = [["Check", "How", "Pass"],
          ["Every key speaks", "press all 36 keys", "right letter or digit, once per press"],
          ["Keys don't stick", "press each key at its corners", "springs back every time"],
          ["Practice dots", "raise and lower each dot 5 times", "latches up 1 mm and back flush"],
          ["CHECK", "short press, 2 s hold", "checks; skips"],
          ["Sliders", "every position", "the board says the new position"],
          ["Volume", "press quieter and louder", "one step per press"],
          ["Headphones", "plug in earphones", "speaker silent; level measured below 85 dB"],
          ["Charging", "USB-C charger for 30 minutes", "charge status spoken; cell stays cool"],
          ["Sleep", "leave 5 minutes", "board sleeps; CHECK wakes it"],
          ["Battery life", "full charge, normal use", "at least 8 hours (target)"],
          ["Touch quality", "a Braille reader feels every key and sign", "dots round and clear; no sharp edges"]]
    trouble = [["Problem", "Likely cause", "Fix"],
               ["A key fires twice or not at all", "switch misaligned or key rubbing", "check the key's orientation and the frame opening"],
               ["A practice dot won't latch", "cap sitting on the switch body", "check the 7.3 mm switch height; replace the switch"],
               ["No sound", "DFPlayer power, card or files", "check file names (01/001.mp3); reseat the card"],
               ["Speaker silent, no headphones", "jack contact not closing", "check the jack is the 5-pin switched type"],
               ["Board won't charge", "charger outside 0-45 °C or NTC open", "let it cool or warm; check the NTC wiring"],
               ["Slider reads the wrong position", "resistor ladder values", "measure the ladder voltages"]]
    st = [B.h1("Before you start"),
          B.note("<b>Safety.</b> Adults build Sparsh, not children. Use only a new, BIS-registered LiPo cell with a "
                 "protection board; never puncture, bend or short it, and never charge it unattended during "
                 "the first tests. Solder and print PETG in a ventilated room.", D.WARN),
          B.sp(),
          *B.bullets(["The circuit boards and the firmware are not designed yet. This guide covers everything else, "
                      "and the steps that will apply once the boards exist.",
                      "Parts and prices: 04_COMPONENT_BOM.csv and 03_PROJECT_BUDGET.xlsx.",
                      "All print files are in the project repository: cad/out/stl (halves) and cad/out/onepiece/stl."]),
          B.h2("Tools"),
          *B.bullets(["FDM 3D printer, 0.4 mm nozzle, PETG-capable (a 180 x 180 mm bed for halves, about "
                      "280 x 165 mm for one piece)",
                      "Soldering iron, solder, flux, side cutters, tweezers, multimeter",
                      "Small cross-head screwdriver for M2 screws; masking tape; double-sided foam tape",
                      "Sound level meter, for the headphone safety check"]),
          B.h2("Before printing: measure the parts you bought"),
          B.table([["Part", "Value in the CAD", "Why"],
                   ["Latching switch", "7.3 mm tall, 1.0 mm lock travel", "practice-dot height"],
                   ["Side (volume) switch", "body 4.3 mm tall at most", "fits under the sheet"],
                   ["Headphone jack", "body 10.9 x 12.0 x 6.0 mm, collar 6.0 mm", "collar must line up with its hole"],
                   ["Speaker", "28 mm, 5.2 mm thick", "speaker cup"],
                   ["Pico, DFPlayer", "4.2 and 3.6 mm tall", "frame openings"]], [1.3, 2, 1.6]),
          B.p("If a value differs, change the constant in cad/sparsh_cad.py and rebuild (README, \"Rebuild\"). "
              "Run tests/stress_tests.py afterwards.", "small"),
          B.h1("1. Printing"),
          B.table(prints, [2.2, 0.8, 1, 2.2]),
          B.sp(),
          *B.bullets(["Keys and caps: 0.08-0.12 mm layers, 100% infill.",
                      "Top sheet: 0.2 mm layers, then 0.08-0.12 mm for the top 1 mm, so the dots and logo come out "
                      "round. Optional: a filament change at 3.0 mm prints every raised mark in a second colour.",
                      "Frame and case: 0.2 mm layers, 4 walls, 25-30% infill.",
                      "<b>First, a test print:</b> key_b, key_q and a piece of the top sheet with one number sign. "
                      "Let a Braille reader feel them and try to pick a dot off with a fingernail. If dots break, "
                      "switch the CAD to steel balls (DOTS = \"balls\")."]),
          B.h1("2. Preparing the electronics"),
          *B.bullets(["Charger: replace the TP4056 module's RPROG resistor with 2.4 kohm (0.5 A) and wire a 10 k NTC "
                      "on the cell to its TEMP pin.",
                      "Amplifier: set the PAM8302 trim pot so the loudest setting doesn't overdrive a 0.5 W speaker.",
                      "Headphone jack: solder the 5-pin PJ-307 to its small board and trim the pins to about 0.8 mm.",
                      "Voice: record each letter, digit and phrase; save as MP3 in numbered folders on the microSD "
                      "card (06_SYSTEM_ARCHITECTURE, section 4).",
                      "Circuit boards: to be designed. Use through-hole switches and label every connector."]),
          B.h1("3. Assembly"),
          *B.numbered(["In the bottom case, fix these with double-sided foam tape so nothing falls out in step 7: the "
                       "battery on its pad in its bay, the speaker in its cup, the charger in its cradle (USB-C in "
                       "the right wall), and the amplifier next to the speaker.",
                       "Set the jack's board between its two rails and slide it forward until the collar is flush "
                       "with the outside of the wall; tape it. A tab on the frame drops in behind it on closing.",
                       "Push the two volume caps into their holes from inside (bar at the front, cross behind) and "
                       "hold them with masking tape outside.",
                       "Lay the top sheet face down on a soft cloth.",
                       "Drop in each key (its cut corner matches the hole), the 6 practice caps, CHECK and the 3 "
                       "slider caps.",
                       "Lay the frame on top, then the four circuit boards, switches down into the frame's "
                       "openings. Plug in the wires from the case.",
                       "Turn the case over and lower it onto the stack.",
                       "Fit about 30 M2 x 10 screws through the floor without over-tightening. Peel off the tape, "
                       "fit the rubber feet, and turn the board over."]),
          B.img(PATH_IMG["guide_inside"], max_h=300), B.caption("Where each part sits."),
          B.h1("4. Quality checks"), B.table(qa, [1.3, 1.8, 2]),
          B.h1("5. Troubleshooting"), B.table(trouble, [1.6, 1.6, 2]),
          B.h1("6. Care and repair"),
          *B.bullets(["The practice-dot switches are rated 10,000 cycles: dot 1 may need replacing after about "
                      "80-160 school days. Keep the 6 spares from the BOM.",
                      "Store and charge the board below 45 °C, out of direct sun. A swollen battery must be "
                      "replaced, not pressed back.",
                      "Wipe with a damp cloth; the board is not water-resistant."])]
    doc.build(st)


# ===================================================================== 08 pilot
def doc_pilot():
    doc, B = new_doc("08_PILOT_PLAN.pdf", "08", "Pilot plan",
                     "A 6-week pilot of 10 boards in 1-2 schools for blind children")
    measures = [["What we measure", "How", "When"],
                ["Letter and digit recognition", "teacher reads out 36 characters in random order; child finds "
                 "the key; count correct", "week 0 and week 6"],
                ["Forming letters", "10 letters formed in the practice cell; count correct", "week 0 and week 6"],
                ["Use", "minutes and number of presses per session (observation sheet)", "every session"],
                ["Child experience", "3-face scale (happy, neutral, sad), read aloud", "weeks 1, 3 and 6"],
                ["Teacher view", "short interview: usefulness, problems, changes", "weeks 3 and 6"],
                ["Device reliability", "incident log: failures, stuck keys, battery problems", "every session"],
                ["Battery", "hours of use per charge", "throughout"]]
    st = [B.h1("1. Purpose"),
          *B.bullets(["Find out whether children aged about 6-10 who are starting Braille can use Sparsh on their "
                      "own, and whether their letter recognition improves during the pilot.",
                      "Find what to change before building more boards: touch, sound, controls, durability.",
                      "This is a small feasibility pilot, not a controlled trial. It can't prove that Sparsh works "
                      "better than other methods."]),
          B.h1("2. Design"),
          B.table([["Sites", "1-2 schools for blind children (partners to be found)"],
                   ["Children", "8-20 beginners in English Braille, about 6-10 years, chosen by the teachers"],
                   ["Boards", "10, with headphones and spare parts"],
                   ["Duration", "6 weeks; 3 sessions a week, about 20 minutes each, during normal Braille time"],
                   ["Supervision", "a teacher is present at every session; the project team visits weekly"],
                   ["Optional", "with two groups, a crossover: one group uses Sparsh in weeks 1-3, the other in "
                                "weeks 4-6"]], [1, 4], header=False),
          B.h1("3. Measures"), B.table(measures, [1.6, 3, 1.2]),
          B.h1("4. Success criteria (proposed, to agree with the teachers)"),
          *B.bullets(["At least 80% of sessions run without a device problem.",
                      "Most children can find and press the key for a spoken letter by week 6.",
                      "Teachers say they would keep using the board.",
                      "No safety incidents."]),
          B.h1("5. Timeline"), B.img(DIAG["gantt"]),
          B.h1("6. Safeguarding, consent and privacy"),
          *B.bullets(["Written permission from each school's head before anything starts.",
                      "Consent from a parent or guardian for every child (Annex A), offered in print, large print "
                      "and Braille, and read aloud where needed. Assent from every child (Annex B).",
                      "Children can stop at any time without giving a reason.",
                      "A teacher is present at every session. The project team is never alone with a child.",
                      "No photos, audio or video without separate written consent.",
                      "Children are recorded by code only (for example S1-07). The list linking codes to names "
                      "stays with the school.",
                      "The board stores no personal data.",
                      "Before each session: check the board for damage, charge it, and use only volume-limited "
                      "headphones. Measure the headphone level before the pilot.",
                      "Any injury, battery swelling, overheating or broken part: stop using that board and log it "
                      "(Annex E)."]),
          B.h1("7. Roles"),
          B.table([["Role", "Who", "Does"],
                   ["Project lead", META["author"], "boards, training, data, report"],
                   ["Teacher(s)", "partner school", "run sessions, observe, give feedback"],
                   ["Braille adviser", "to be found", "check the touch quality and the test materials"],
                   ["School head", "partner school", "permission and safeguarding oversight"]], [1, 1.2, 2.5]),
          B.h1("8. Pilot risks"),
          B.table([["Risk", "Mitigation"],
                   ["Boards fail during the pilot", "spare boards and parts; quality checks before delivery"],
                   ["Children prefer Hindi or regional Braille", "ask the schools first; voice files can be changed"],
                   ["Too few sessions happen", "fit sessions into normal Braille time; weekly check-ins"],
                   ["Headphones too loud", "volume-limited headphones; measured level; firmware cap"]], [2, 3]),
          PageBreak(),
          B.h1("Annex A: Parent or guardian consent (template)"),
          B.p("Project: Sparsh talking Braille practice board. School: ______________________"),
          *B.bullets(["Your child is invited to try a new Braille practice board for 6 weeks, about 20 minutes, 3 times "
                      "a week, during normal Braille time, with their teacher present.",
                      "Your child will be asked to find letters and form them with the board's dots. Their results "
                      "are written down with a code, not their name.",
                      "Taking part is voluntary. Your child can stop at any time, and saying no will not affect their "
                      "schooling in any way.",
                      "No photos, audio or video will be taken unless you agree below.",
                      f"Questions: {META['author']}, {META['email']}, or the class teacher."]),
          B.table([["I agree that my child can take part", "Yes / No"],
                   ["I agree to photos of my child's hands using the board", "Yes / No"],
                   ["Child's name", ""], ["Parent or guardian's name", ""], ["Signature or thumbprint, date", ""]],
                  [3, 2], header=False),
          B.h1("Annex B: Child assent (read aloud)"),
          B.p("\"We made a board that talks. When you press a key, it says the letter. It can also ask you to make "
              "letters with big dots. We'd like you to try it with your teacher a few times a week. If you don't "
              "want to, or want to stop at any time, that's fine and nobody will mind. Would you like to try it?\" "
              "Record: yes / no, and the date."),
          B.h1("Annex C: Session observation sheet"),
          B.table([["Date", "Child code", "Minutes", "Mode used", "Problems seen", "Child's face (1-3)"],
                   ["", "", "", "", "", ""], ["", "", "", "", "", ""], ["", "", "", "", "", ""]],
                  [1, 1, 0.8, 1, 2.4, 1]),
          B.h1("Annex D: Teacher feedback (week 3 and week 6)"),
          *B.numbered(["How often did the children use the board? What did they use most?",
                       "What helped them? What confused them?",
                       "Did the board change your teaching time? How?",
                       "What broke, stuck or annoyed you?",
                       "Would you keep using it? What should change first?"]),
          B.h1("Annex E: Device incident log"),
          B.table([["Date", "Board no.", "What happened", "Child hurt? (Y/N)", "Action taken"],
                   ["", "", "", "", ""], ["", "", "", "", ""], ["", "", "", "", ""]], [1, 0.8, 2.6, 1, 1.6])]
    doc.build(st)


# ===================================================================== 09 research
def doc_research():
    doc, B = new_doc("09_RESEARCH_AND_EXISTING_SOLUTIONS.pdf", "09", "Research and existing solutions",
                     "The need, the standards Sparsh follows, and how it compares", sub="evidence")
    keys = ["who", "npcb", "ijo", "cost", "annie", "anniefaq", "niti", "taptilo", "taptiloprice", "buzz", "cmu",
            "cmuopen", "bana", "ukaaf", "meity", "bistoys", "pib", "petg", "force", "swell", "pico", "esp32", "latch",
            "slide", "pam", "pj307", "apem", "lipo", "ts06"]
    n = {k: i for i, k in enumerate(keys, 1)}
    st = [B.h1("1. The need"),
          *B.bullets([f"At least 2.2 billion people have a vision impairment worldwide [{n['who']}].",
                      f"India's National Blindness and Visual Impairment Survey (2015-19) found blindness "
                      f"prevalence of 0.36%, down from 1% in 2006-07 [{n['npcb']}]; that is over 47 lakh people [{n['ijo']}].",
                      f"Visual impairment and blindness cost India an estimated INR 1,158 billion in 2019 [{n['cost']}].",
                      "Most blindness in these surveys is in older adults (cataract). I did not find a reliable "
                      "current count of blind school-age children in India, or of Braille literacy rates.",
                      f"Indian schools also teach Bharati Braille for Indian scripts [{n['pib']}]. Sparsh covers "
                      "English letters and digits only; its voice files can be changed, but its keys are English."]),
          B.h1("2. Braille standards and Sparsh"),
          B.table([["Measure", "Standard", "Sparsh"],
                   ["Dot base diameter", f"1.44 mm nominal (BANA) [{n['bana']}]; 1.5 +/- 0.25 mm (UKAAF) [{n['ukaaf']}]",
                    f"{2 * C.DOT_A:.1f} mm"],
                   ["Dot spacing in a cell", "2.34 mm (BANA)", f"{C.DOT_S} mm"],
                   ["Cell spacing", "about 6.2 mm (BANA)", f"{C.BRAILLE_CELL} mm (logo Braille)"],
                   ["Dot height", "0.48 mm for paper Braille (BANA); signage uses taller dots",
                    f"{C.DOT_H} mm, for printed parts that must survive children (to be touch-tested)"],
                   ["Practice cell", "no standard (teaching aid)", f"{C.CAP_D:.0f} mm dots, {C.PRAC_PITCH:.0f} mm apart"]],
                  [1.2, 2.6, 2]),
          B.h1("3. Existing solutions"),
          B.table([["Product", "What it is", "Price found", "Notes"],
                   ["Annie, Thinkerbell Labs (India)", f"self-learning Braille device: tactile hardware, voice-guided "
                    f"lessons, real-time feedback; reading, writing and typing [{n['annie']}] [{n['niti']}]",
                    "not published on the pages checked", f"company states students learn 39% faster [{n['anniefaq']}]"],
                   ["Taptilo, OHFA Tech (Korea)", f"Braille display, magnetic Braille blocks, audio feedback, an app [{n['taptilo']}]",
                    f"US$900 [{n['taptiloprice']}]", "teacher-led or self-led"],
                   ["BrailleBuzz, APH (USA)", f"instructional toy for ages 2-5; speaks dots and letters [{n['buzz']}]",
                    "not checked", "pre-reading age group"],
                   ["Braille Writing Tutor, CMU", f"electronic slate and stylus with audio feedback [{n['cmu']}]",
                    "open design", f"field-tested in Bangalore in 2006; specs released in 2010 [{n['cmuopen']}]"],
                   ["Sparsh", "reading keys with real-size Braille + a jumbo practice cell; offline; battery",
                    "target ₹2,000-3,000", "design stage, not yet built"]], [1.3, 2.6, 1, 1.6]),
          B.h1("4. Where Sparsh fits"),
          *B.bullets(["Annie and Taptilo are more capable products, and they exist. Sparsh aims at a narrower "
                      "job: the first months of letter and digit practice, offline, at a much lower price.",
                      "The CMU tutor shows that low-cost Braille tutors can be field-tested in India, and that "
                      "open designs can spread.",
                      "Nothing here is proven for Sparsh until a pilot with children is done (08_PILOT_PLAN)."]),
          B.h1("5. Safety and compliance research"),
          *B.bullets([f"Lithium cells sold in India must be BIS-registered under IS 16046 [{n['meity']}].",
                      f"Toys in India need BIS certification (IS 9873; IS 15644 for electric toys) [{n['bistoys']}]. "
                      "I don't know whether Sparsh would count as a toy or an educational aid; ask BIS before "
                      "selling it widely.",
                      f"PETG instead of PLA: PLA softens at 55-60 °C, PETG at 80-85 °C [{n['petg']}].",
                      f"Reading force: beginners press firmly and unevenly [{n['force']}]; no reliable figure for "
                      "children was found, so the keys use stiff 260 gf switches and an 80 ms press filter.",
                      f"Battery swelling allowance follows published pouch-cell guidance [{n['swell']}]."]),
          B.h1("6. Component sources"),
          B.p(f"Datasheets used for the CAD sizes: [{n['pico']}] [{n['esp32']}] [{n['latch']}] [{n['slide']}] [{n['pam']}] "
              f"[{n['pj307']}] [{n['apem']}] [{n['lipo']}] [{n['ts06']}]. Store listings for prices are in 04_COMPONENT_BOM.csv."),
          *refs_section(B, keys)]
    doc.build(st)


# ===================================================================== 10 risks
def doc_risks():
    doc, B = new_doc("10_RISK_AND_SAFETY_REGISTER.pdf", "10", "Risk and safety register",
                     "What could go wrong, how likely it is, and what the design does about it")
    R = [["ID", "Risk", "Likelihood", "Impact", "Mitigation in the design", "Status"],
         ["S1", "Battery fire or swelling", "low", "high", "BIS-registered cell with protection; 0.5 A charging only at "
          "0-45 °C (NTC); walled bay under a slab; 0.4 mm gap for swelling", "designed; test charging temperature"],
         ["S2", "Small parts swallowed", "low", "high", "every key, cap and button is captive; dots tested by fingernail "
          "before use; steel-ball option", "designed; fingernail test pending"],
         ["S3", "Hearing damage from headphones", "medium", "high", "series resistors; firmware volume cap with plug "
          "detect; volume-limited headphones; measure the level", "open (warning)"],
         ["S4", "Heat softens the case", "medium", "medium", "PETG (80-85 °C) instead of PLA", "designed"],
         ["S5", "Sharp edges or pinch points", "low", "medium", "outside edges rounded at least 1 mm; no screw heads on "
          "top; a Braille reader checks the first print", "check on the first print"],
         ["R1", "Practice-dot switches wear out", "high", "medium", "6 spares per board; switches on a small separate "
          "board; long-life part doesn't fit", "open (warning)"],
         ["R2", "Keys fire while a child is only reading", "medium", "medium", "260 gf switches; speak after 80 ms "
          "held", "test with children"],
         ["R3", "Printed dots break off", "medium", "high", "fine layers, PETG; fingernail test; steel-ball option",
          "test pending"],
         ["R4", "A hard push breaks a side volume switch", "medium", "low", "cap stops 0.4 mm proud; push test",
          "open (warning)"],
         ["R5", "Bought parts differ from the CAD", "high", "medium", "every size is a named constant; measure before "
          "printing; automated checks re-run", "process in place"],
         ["R6", "Water spill kills the electronics", "medium", "high", "conformal coating; battery in its own bay; "
          "drain holes after a spill test", "test pending"],
         ["R7", "Cost above ₹3,000", "medium", "medium", "quotes after PCB design; cheaper parts where tests allow",
          "open"],
         ["R8", "Schools teach another Braille script first", "medium", "high", "ask schools first; voice files can "
          "change; keys are English", "open"],
         ["R9", "BIS toy rules apply", "unknown", "medium", "ask BIS before selling widely", "open"],
         ["R10", "Firmware or boards take longer than planned", "medium", "medium", "simple, documented rules; "
          "mentor review; timeline buffer", "open"]]
    st = [B.p("Likelihood and impact are my judgement before any prototype exists. They change as tests are done."),
          B.table(R, [0.4, 1.5, 0.7, 0.6, 2.8, 1.3]),
          B.h1("Safety rules for anyone building or testing Sparsh"),
          *B.bullets(["Adults assemble and repair the boards. Children only use finished, checked boards.",
                      "Only new, BIS-registered LiPo cells with a protection board. Never a salvaged phone battery.",
                      "Charge with a normal USB phone charger, below 45 °C, away from bedding.",
                      "Stop using any board that is swollen, hot, cracked or missing a part, and log it.",
                      "Headphones: use volume-limited ones and check the level before giving them to a child."]),
          B.h1("Compliance"),
          *B.bullets(["Battery: BIS registration under IS 16046 (required for lithium cells sold in India).",
                      "Toy or educational aid: BIS toy standards may apply (IS 9873, IS 15644). Not yet known.",
                      "Data: the board stores no personal data. The pilot records children by code only."])]
    doc.build(st)


# ===================================================================== 11 tests
def doc_tests():
    doc, B = new_doc("11_TEST_AND_VERIFICATION_REPORT.pdf", "11", "Test and verification report",
                     "What the automated checks prove, what they don't, and the tests still to do")
    sections = []
    cur = None
    for ln in TEST_OUT.splitlines():
        if ln[:2].isdigit() or (ln[:1].isdigit() and ln[1:2] == "."):
            cur = [ln.strip(), 0, 0, 0]
            sections.append(cur)
        elif cur and "  PASS  " in ln:
            cur[1] += 1
        elif cur and "  FAIL  " in ln:
            cur[2] += 1
        elif cur and "  WARN  " in ln:
            cur[3] += 1
    rows = [["Test section", "Pass", "Fail", "Warn"]] + [[s[0], s[1], s[2], s[3]] for s in sections]
    plan = [["Test on the first prototypes", "Method", "Pass criterion"],
            ["Dot strength", "fingernail flick on 10 dots per print", "no dot breaks"],
            ["Touch quality", "a Braille reader reads every key and sign", "all read correctly"],
            ["Reading force", "children read keys without pressing", "no false key presses"],
            ["Practice-dot life", "count presses during the pilot", "matches the 10,000-cycle estimate"],
            ["Headphone level", "sound level meter, loudest setting", "below 85 dB"],
            ["Charging", "full charge at room temperature", "cell below 45 °C; stops when full"],
            ["Battery life", "normal use from full", "at least 8 hours"],
            ["Side buttons", "hard thumb push, 20 times", "no damage"],
            ["Drop", "60 cm onto a hard floor, 3 times", "still works; nothing loose"],
            ["Spill", "a cup of water on the top", "decide on drain holes and coating"]]
    st = [B.h1("1. Summary"),
          B.table([["Automated checks", f"{N_PASS} passed, {N_FAIL} failed, {len(WARNS)} warnings (exit code {TEST_RC})"],
                   ["CAD clash check", f"{len(CLASH['at_rest'])} overlaps at rest; {len(CLASH['moving'])} collisions with every "
                                       "key, cap, slider and volume button moved through its travel"],
                   ["Printability", "every part prints without supports (down-facing surfaces checked from the STL files)"],
                   ["Not tested", "no part printed; no circuit board; no firmware; no use by children"]],
                  [1.2, 4], header=False),
          B.h1("2. What the checks cover"),
          B.table(rows, [4, 0.5, 0.5, 0.5]),
          B.h1("3. Open warnings"), *B.bullets(WARNS),
          B.h1("4. Verified, computed, assumed"),
          *B.bullets(["<b>Verified from datasheets:</b> switch heights and travels, pin count, sleep current, charge "
                      "limits, jack and amplifier behaviour.",
                      "<b>Computed from the CAD:</b> heights, clearances, clashes, bridges, screw engagement.",
                      "<b>Computed from assumed inputs:</b> sheet flex (PETG modulus), screw pull-out, dot strength, "
                      "plug force, battery life in use. These must be measured."]),
          B.h1("5. Tests still to do"), B.table(plan, [1.4, 2.2, 1.8]),
          PageBreak(),
          B.h1("Appendix: full output of tests/stress_tests.py"),
          *[Paragraph(D.html.escape(ln) or "&nbsp;", S["mono"]) for ln in TEST_OUT.splitlines()]]
    doc.build(st)


# ===================================================================== 12 design review
def doc_review():
    doc, B = new_doc("12_DESIGN_REVIEW.pdf", "12", "Design review",
                     "The harsh review behind every design change (from docs/DESIGN_REVIEW.md)", sub="evidence")
    text = open(os.path.join(ROOT, "docs", "DESIGN_REVIEW.md"), encoding="utf-8").read()
    doc.build(D.md_story(text, B))


def write_index():
    files = [("01_PROJECT_BRIEF.pdf", "What Sparsh is, the need, status, cost, plan and team (start here)"),
             ("02_PROJECT_PRESENTATION.pdf", "13 slides for a pitch or review panel"),
             ("03_PROJECT_BUDGET.xlsx", "Per-board cost, project budget with contingency, assumptions (live formulas)"),
             ("04_COMPONENT_BOM.csv", "Bill of materials with specifications, quantities, prices and sources"),
             ("05_CAD_PREVIEW.pdf", "Renders, guides, cross-sections and every printed part"),
             ("06_SYSTEM_ARCHITECTURE.pdf", "Mechanical, electronic and firmware design; pin map; power budget"),
             ("07_BUILD_AND_ASSEMBLY_GUIDE.pdf", "Printing, assembly, quality checks, troubleshooting"),
             ("08_PILOT_PLAN.pdf", "6-week school pilot, measures, safeguarding, consent templates"),
             ("10_RISK_AND_SAFETY_REGISTER.pdf", "Risks, mitigations, safety rules, compliance"),
             ("11_TEST_AND_VERIFICATION_REPORT.pdf", "Results of the automated checks and the tests still to do"),
             ("SUPPORTING_EVIDENCE/09_RESEARCH_AND_EXISTING_SOLUTIONS.pdf", "The need, Braille standards, existing products, sources"),
             ("SUPPORTING_EVIDENCE/12_DESIGN_REVIEW.pdf", "The full design review"),
             ("SUPPORTING_EVIDENCE/stress_test_output.txt", "Raw output of tests/stress_tests.py"),
             ("SUPPORTING_EVIDENCE/clash_report.json", "CAD clash check result")]
    lines = ["# Sparsh application package", "",
             f"Version {META['version']}, {META['date']}. Prepared by {META['author']} ({META['email']}).", "",
             META["status"], "", "| File | Contents |", "|---|---|"]
    lines += [f"| `{f}` | {d} |" for f, d in files]
    lines += ["", "## Key numbers", "",
              f"- Per-board cost: {rng(PER_LO, PER_HI)} (estimate; {rng(LISTED_LO, LISTED_HI)} from listed prices).",
              f"- Funding for 3 prototypes and a 10-board pilot: {rng(TOT_LO, TOT_HI, 100)}, including 15% contingency.",
              f"- Automated checks: {N_PASS} passed, {N_FAIL} failed, {len(WARNS)} warnings.", "",
              "## Rebuilding", "",
              "Everything here is generated from the design data. After any change, run "
              "`python tools/build_package.py` from the repository root (see the main README)."]
    open(os.path.join(PKG, "README.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    open(os.path.join(EVID, "stress_test_output.txt"), "w", encoding="utf-8").write(TEST_OUT)
    shutil.copy(os.path.join(CAD, "out", "clash_report.json"), os.path.join(EVID, "clash_report.json"))


def main():
    if TEST_RC != 0:
        sys.exit("stress tests failed: fix the design before building the package")
    if os.path.isdir(PKG):
        shutil.rmtree(PKG)
    os.makedirs(EVID)
    for f in (doc_brief, doc_slides, write_budget, doc_cad, doc_arch, doc_build, doc_pilot, doc_research,
              doc_risks, doc_tests, doc_review, write_index):
        f()
        print("built", f.__name__)
    shutil.rmtree(TMP, ignore_errors=True)
    print(f"per board {rng(PER_LO, PER_HI)}; project {rng(TOT_LO, TOT_HI, 100)}; checks {N_PASS}/{N_FAIL}/{len(WARNS)}")


if __name__ == "__main__":
    main()
