#!/usr/bin/env python3
"""
Photo-style renders of every Sparsh key piece (concept, not CAD).

Outputs:
  images/key-pieces/letter_a.png ... letter_z.png   one loose piece per letter
  images/key-pieces/digit_1.png ... digit_0.png     each digit key in the board,
                                                    with the number sign on the board
  images/08_all_36_key_pieces.png                   contact sheet of all 36 pieces
  images/09_key_piece_anatomy.png                   top and underside of one piece
  renders/slot_2.png                                used by make_concept_images.py

Run: python make_key_photos.py   (needs numpy and matplotlib)
"""
import os
import time

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Circle  # noqa: E402

import render as R  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "images")
KP = os.path.join(IMG, "key-pieces")
RND = os.path.join(HERE, "renders")
for d in (IMG, KP, RND):
    os.makedirs(d, exist_ok=True)

PAT = {
    "a": "1", "b": "12", "c": "14", "d": "145", "e": "15",
    "f": "124", "g": "1245", "h": "125", "i": "24", "j": "245",
    "k": "13", "l": "123", "m": "134", "n": "1345", "o": "135",
    "p": "1234", "q": "12345", "r": "1235", "s": "234", "t": "2345",
    "u": "136", "v": "1236", "w": "2456", "x": "1346", "y": "13456",
    "z": "1356",
}
NUM_SIGN = "3456"
DIGITS = "1234567890"
D2L = dict(zip(DIGITS, "abcdefghij"))
LETTERS = "abcdefghijklmnopqrstuvwxyz"

C_DOT, C_NUM, C_EMPTY = "#1F2D3D", "#E07B00", "#B5B5B5"
C_TEXT, C_NOTE = "#222222", "#555555"
SS = 2  # supersampling factor


def dots_text(p):
    return "dot " + p if len(p) == 1 else "dots " + "-".join(p)


def dotmap(ax, x0, y0, dots, color, s=1.0, r=0.32, label=None, fs=10, numbers=True):
    """Small 2 x 3 dot diagram with its top-left dot at (x0, y0)."""
    on = {int(c) for c in dots}
    for n in range(1, 7):
        col, row = (0 if n <= 3 else 1), (n - 1) % 3
        x, y = x0 + col * s, y0 - row * s
        if n in on:
            ax.add_patch(Circle((x, y), r, fc=color, ec="none"))
        else:
            ax.add_patch(Circle((x, y), r, fc="white", ec=C_EMPTY, lw=1.0, ls=(0, (2, 1.5))))
        if numbers:
            ax.text(x + (-0.62 if col == 0 else 0.62) * s, y, str(n), ha="center",
                    va="center", fontsize=fs - 1, color=C_NOTE)
    if label:
        ax.text(x0 + 0.5 * s, y0 - 2 * s - 0.75 * s, label, ha="center", va="top",
                fontsize=fs, color=color, linespacing=1.2)


def footer(fig, text="Concept render, not CAD. Sizes are starting values; colours "
                     "are only for clarity."):
    fig.text(0.012, 0.012, text, fontsize=9, color="#777777", style="italic", va="bottom")


# ------------------------------------------------------------------ renders
def render_all():
    light = R.make_light()
    t0 = time.time()
    cam = R.Camera((0, 0, 2.4), 28, 52, 160, 26, 800 * SS, 640 * SS)
    base = R.render_base("key", cam, light)
    letters = {ch: R.shade(base, cam, "key", R.key_domes(PAT[ch]), light, ss=SS)
               for ch in LETTERS}
    print(f"letters rendered in {time.time() - t0:.0f}s")

    t0 = time.time()
    camu = R.Camera((0, 0, 2.75), 28, -58, 160, 26, 800 * SS, 640 * SS)
    lu = R.make_light(below=True)
    baseu = R.render_base("under", camu, lu)
    under = R.shade(baseu, camu, "under", [], lu, ss=SS)
    print(f"underside rendered in {time.time() - t0:.0f}s")

    t0 = time.time()
    cams = R.Camera((-4.0, 0, 7.0), 24, 50, 200, 36, 900 * SS, 640 * SS)
    bases = R.render_base("slot", cams, light)
    ns = R.key_domes(NUM_SIGN, z_top=R.SLOT_TOP, cx=R.NS_DX, alb=R.BOARD_ALB)
    slots = {}
    for dg in DIGITS:
        domes = R.key_domes(PAT[D2L[dg]], z_top=R.SLOT_TOP + R.LATCH) + ns
        slots[dg] = R.shade(bases, cams, "slot", domes, light, ss=SS)
    print(f"digit slots rendered in {time.time() - t0:.0f}s")
    return dict(cam=cam, letters=letters, camu=camu, under=under, cams=cams, slots=slots)


# ------------------------------------------------------- single-key pages
def letter_page(ch, img):
    fig = plt.figure(figsize=(11, 6.4), dpi=100)
    ax = fig.add_axes([0.0, 0.0, 0.727, 1.0])
    ax.imshow(img)
    ax.axis("off")
    ai = fig.add_axes([0.727, 0.0, 0.273, 1.0])
    ai.set_xlim(0, 3)
    ai.set_ylim(0, 6.4)
    ai.set_aspect("equal")
    ai.axis("off")
    ai.text(1.5, 5.85, ch, ha="center", va="top", fontsize=64, fontweight="bold",
            color=C_TEXT)
    ai.text(1.5, 4.2, dots_text(PAT[ch]), ha="center", va="top", fontsize=15, color=C_TEXT)
    dotmap(ai, 1.1, 3.35, PAT[ch], C_DOT, s=0.8, r=0.24)
    ai.text(1.5, 1.15, "One printed piece.\nThe cut corner marks\nthe dot-1 corner.",
            ha="center", va="top", fontsize=10.5, color=C_NOTE, linespacing=1.35)
    fig.text(0.015, 0.975, f"Key piece: {ch}", fontsize=15, fontweight="bold",
             color=C_TEXT, va="top")
    footer(fig)
    fig.savefig(os.path.join(KP, f"letter_{ch}.png"), facecolor="white")
    plt.close(fig)


def digit_page(dg, img):
    letter = D2L[dg]
    fig = plt.figure(figsize=(12, 6.4), dpi=100)
    ax = fig.add_axes([0.0, 0.0, 0.75, 1.0])
    ax.imshow(img)
    ax.axis("off")
    ai = fig.add_axes([0.75, 0.0, 0.25, 1.0])
    ai.set_xlim(0, 3)
    ai.set_ylim(0, 6.4)
    ai.set_aspect("equal")
    ai.axis("off")
    ai.text(1.5, 5.85, dg, ha="center", va="top", fontsize=64, fontweight="bold",
            color=C_TEXT)
    ai.text(1.5, 4.25, f"number sign + {letter} pattern", ha="center", va="top",
            fontsize=12.5, color=C_TEXT)
    dotmap(ai, 0.45, 3.3, NUM_SIGN, C_NUM, s=0.62, r=0.2, label="on the\nboard", fs=10,
           numbers=False)
    dotmap(ai, 1.93, 3.3, PAT[letter], C_DOT, s=0.62, r=0.2, label="on the\nkey", fs=10,
           numbers=False)
    ai.text(1.5, 1.05, f"The key is the same\nprinted piece as {letter}.\nThe board makes it {dg}.",
            ha="center", va="top", fontsize=10.5, color=C_NOTE, linespacing=1.35)
    fig.text(0.015, 0.975, f"Digit {dg}: key in the board, number sign on the board surface",
             fontsize=15, fontweight="bold", color=C_TEXT, va="top")
    footer(fig, "Concept render, not CAD. The key is shown up (switch released). "
                "Colours are only for clarity.")
    fig.savefig(os.path.join(KP, f"digit_{dg}.png"), facecolor="white")
    plt.close(fig)


# ------------------------------------------------------------ contact sheet
def contact_sheet(letters):
    fig = plt.figure(figsize=(20, 10.9), dpi=120)
    fig.text(0.012, 0.988, "All 36 key pieces", fontsize=22, fontweight="bold",
             color=C_TEXT, va="top")
    fig.text(0.012, 0.955, "Each piece is printed in one go: the rectangle, its Braille "
             "domes and the socket underneath. The cut corner is always at dot 1.",
             fontsize=13, color=C_NOTE, va="top")
    rows = [("a-j", "abcdefghij"), ("k-t   (a-j + dot 3)", "klmnopqrst"),
            ("u-z   (a-e + dots 3, 6; w is j + dot 6)", "uvwxyz"),
            ("digits 1-0   (same pieces as a-j)", DIGITS)]
    crop = (slice(40, 620), slice(60, 760))          # 580 x 700 px of each photo
    fw, fh = fig.get_size_inches()
    tile_w = 0.0925
    tile_h = tile_w * fw / fh * 580 / 700            # match the crop's aspect ratio
    x0, y_top = 0.03, 0.915
    box = dict(boxstyle="round,pad=0.25", fc="white", ec="none", alpha=0.85)
    for r, (title, chars) in enumerate(rows):
        yb = y_top - (r + 1) * (tile_h + 0.058)
        fig.text(x0, yb + tile_h + 0.008, title, fontsize=12.5, color=C_TEXT,
                 fontweight="bold", va="bottom")
        for i, ch in enumerate(chars):
            ax = fig.add_axes([x0 + i * (tile_w + 0.0035), yb, tile_w, tile_h])
            src = letters[D2L[ch]] if ch in DIGITS else letters[ch]
            ax.imshow(src[crop], interpolation="antialiased")
            ax.set_xticks([])
            ax.set_yticks([])
            for s in ax.spines.values():
                s.set_color("#DDDDDD")
            p = PAT[D2L[ch]] if ch in DIGITS else PAT[ch]
            ax.text(0.04, 0.95, ch, transform=ax.transAxes, fontsize=16, fontweight="bold",
                    color=C_TEXT, va="top", bbox=box)
            if ch in DIGITS:
                ax.text(0.96, 0.95, f"= {D2L[ch]} piece", transform=ax.transAxes,
                        fontsize=10, color=C_TEXT, va="top", ha="right", bbox=box)
            ax.text(0.04, 0.05, dots_text(p), transform=ax.transAxes, fontsize=9.5,
                    color=C_TEXT, va="bottom", bbox=box)
    footer(fig, "Concept renders, not CAD. On the board, each digit key gets a fixed number "
                "sign raised on the board surface just left of it (see image 01).")
    fig.savefig(os.path.join(IMG, "08_all_36_key_pieces.png"), facecolor="white")
    plt.close(fig)


# ------------------------------------------------------------- anatomy page
def anatomy(res):
    cam, camu = res["cam"], res["camu"]
    fig = plt.figure(figsize=(16, 8.6), dpi=120)
    fig.text(0.012, 0.985, "One key piece, top and underside (shown: b)", fontsize=20,
             fontweight="bold", color=C_TEXT, va="top")
    fig.text(0.012, 0.945, "Printed in one piece, top side up, no supports. The socket "
             "underneath is your \"small circle\": it pushes onto the switch.",
             fontsize=12.5, color=C_NOTE, va="top")

    def panel(rect, img, camx, title, notes):
        ax = fig.add_axes(rect)
        ax.imshow(img)
        ax.set_xlim(0, img.shape[1])
        ax.set_ylim(img.shape[0], 0)
        ax.axis("off")
        ax.set_title(title, fontsize=13.5, fontweight="bold", color=C_TEXT, pad=6)
        for pt, (tx, ty), text in notes:
            c, rr = camx.project(np.array(pt), ss=SS)[0]
            ax.annotate(text, xy=(c, rr), xytext=(tx, ty), fontsize=11, color=C_TEXT,
                        ha="center", va="center",
                        bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#999999",
                                  lw=0.8, alpha=0.95),
                        arrowprops=dict(arrowstyle="-", color="#333333", lw=1.0,
                                        shrinkA=2, shrinkB=2))
            ax.add_patch(Circle((c, rr), 5, fc="#C0392B", ec="white", lw=1.0, zorder=5))

    d1 = R.dot_offsets("1")[0]
    top_notes = [
        ((d1[0], d1[1], R.KEY_H + R.DOT_H), (640, 60), "domes: dots 1 and 2\n1.5 mm wide, 0.7 mm tall"),
        ((-R.KEY_HX + R.CHAMFER / 2, R.KEY_HY - R.CHAMFER / 2, R.KEY_H), (130, 95),
         "cut corner = dot-1 corner\n(fits the board one way only)"),
        ((3.0, -3.5, R.KEY_H), (690, 300), "top face 12 x 14 mm"),
        ((R.KEY_HX + R.FLANGE_W * 0.6, -2.0, R.FLANGE_T), (690, 470),
         "flange: sits under the board,\nso the key can't be pulled out"),
        ((1.0, -R.KEY_HY, 3.0), (330, 600), "5.5 mm tall in total"),
    ]
    panel([0.01, 0.06, 0.48, 0.83], res["letters"]["b"], cam, "Top (the side the child touches)",
          top_notes)
    under_notes = [
        ((0.0, 0.0, 0.0), (150, 90), "socket: pushes onto\nthe switch plunger"),
        ((R.KEY_HX - R.SKIRT_T / 2, -2.0, 0.0), (650, 560),
         "skirt: slides in the hole\nin the board top"),
        ((-(R.KEY_HX + R.FLANGE_W * 0.5), 1.0, 0.0), (120, 470), "flange"),
        ((-3.4, -3.6, R.KEY_H - R.TOP_T), (330, 610), "hollow inside saves plastic"),
    ]
    panel([0.505, 0.06, 0.48, 0.83], res["under"], camu, "Underside (faces the switch)",
          under_notes)
    footer(fig, "Concept render, not CAD. The socket size (3.2 mm hole) is a placeholder "
                "until we measure the real switch plunger.")
    fig.savefig(os.path.join(IMG, "09_key_piece_anatomy.png"), facecolor="white")
    plt.close(fig)


def main():
    res = render_all()
    for ch in LETTERS:
        letter_page(ch, res["letters"][ch])
    for dg in DIGITS:
        digit_page(dg, res["slots"][dg])
    contact_sheet(res["letters"])
    anatomy(res)
    plt.imsave(os.path.join(RND, "slot_2.png"), res["slots"]["2"])
    # where the number sign and key sit in the slot photo (for labels in image 01)
    pts = np.array([[R.NS_DX, 0.0, R.SLOT_TOP + R.DOT_H],
                    [0.0, -3.0, R.SLOT_TOP + R.LATCH]])
    np.savetxt(os.path.join(RND, "slot_2_points.txt"), res["cams"].project(pts, ss=SS),
               fmt="%.1f")
    print("done")


if __name__ == "__main__":
    main()
