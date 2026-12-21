#!/usr/bin/env python3
"""
Sparsh concept images: a visual explanation of the seven design fixes.

These are concept drawings, not CAD. Values marked "assumed" must be checked
against the real parts, especially the latch drop of the self-locking switch.

Run:    python make_concept_images.py      (needs matplotlib and numpy)
Output: ./images/*.png and ./Sparsh_fixes_concept.pdf
"""
import os

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.colors as mcolors  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402
from matplotlib.patches import (Circle, Ellipse, FancyArrowPatch,  # noqa: E402
                                FancyBboxPatch, Polygon, Rectangle)

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "images")
os.makedirs(OUT, exist_ok=True)

# ---------------------------------------------------------------- Braille data
# Standard English Braille letters. Digits are the number sign + a-j.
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

# ------------------------------------------------- proposed sizes (millimetres)
DOT_D, DOT_H = 1.5, 0.7      # dome dot: base diameter, height (Braille-sign range)
DOT_S, CELL_S = 2.4, 6.2     # dot spacing inside a cell, cell-to-cell spacing
KEY_W, KEY_H = 12.0, 14.0    # single-cell key top (letters and digits)
PITCH_X = 19.0               # key pitch along a letter row
DIGIT_PITCH = 25.0           # digit slot pitch: number sign on the board + key
NS_DX = -9.2                 # number-sign cell centre relative to its digit key
J_PITCH, J_CAP_D = 18.0, 11.0  # jumbo practice cell: dot pitch, cap diameter
LATCH = 1.5                  # ASSUMED latch drop of the switch. Measure the real part.
PLATE_T = 3.0                # top plate thickness
SW_BODY_TOP = -(LATCH + PLATE_T + 1.0) - 1.0  # 1 mm clearance for the press stroke

# --------------------------------------------------------------------- colours
C_BOARD, C_BOARD_EDGE = "#EFE9DD", "#8C7B65"
C_KEY, C_KEY_EDGE = "#D5DEE8", "#4A5A6A"
C_DOT, C_NUM, C_EMPTY = "#1F2D3D", "#E07B00", "#B5B5B5"
C_CAP_UP, C_CAP_FLUSH = "#1F6FA8", "#D9E8F5"
C_CHECK = "#2E9E5B"
C_BAD, C_GOOD = "#C0392B", "#1E8449"
C_TEXT, C_NOTE = "#222222", "#555555"
C_PLATE, C_PCB = "#C9BBA5", "#2E7D32"
C_FINGER = "#F2C29B"
C_DECIDE = "#FFF4CC"


# ===================================================================== helpers
def setup(ax, xlim, ylim):
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_aspect("equal")
    ax.axis("off")


def shade(color, f):
    r, g, b = mcolors.to_rgb(color)
    return (r * f, g * f, b * f)


def title(fig, text, sub=None):
    fig.text(0.02, 0.985, text, fontsize=19, fontweight="bold", va="top", color=C_TEXT)
    if sub:
        fig.text(0.02, 0.951, sub, fontsize=12, va="top", color=C_NOTE)


def footer(fig, text=("Concept drawing, not CAD. Colours are only for explanation; "
                      "the printed parts can all be one colour.")):
    fig.text(0.02, 0.006, text, fontsize=9, color="#777777", va="bottom", style="italic")


def dot_xy(cx, cy, n, s=DOT_S):
    col = 0 if n <= 3 else 1
    row = (n - 1) % 3
    return cx + (col - 0.5) * s, cy + (1 - row) * s


def draw_cell(ax, cx, cy, dots, s=DOT_S, r=DOT_D / 2, color=C_DOT, show_empty=False,
              numbers=False, fs=6, z=5):
    on = {int(c) for c in dots}
    for n in range(1, 7):
        x, y = dot_xy(cx, cy, n, s)
        if n in on:
            ax.add_patch(Circle((x, y), r, fc=color, ec="none", zorder=z))
        elif show_empty:
            ax.add_patch(Circle((x, y), r, fc="white", ec=C_EMPTY, lw=0.8,
                                ls=(0, (2, 1.5)), zorder=z))
        if numbers:
            dx = -(1.9 * r + 0.25 * s) if n <= 3 else (1.9 * r + 0.25 * s)
            ax.text(x + dx, y, str(n), ha="center", va="center", fontsize=fs,
                    color=C_NOTE, zorder=z + 1)


def key_outline(cx, cy, w, h, r=1.8, cut=2.5, n=8):
    """Key top outline: rounded corners, with the dot-1 (top-left) corner cut off."""
    x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2

    def arc(xc, yc, a0, a1):
        a = np.radians(np.linspace(a0, a1, n))
        return list(zip(xc + r * np.cos(a), yc + r * np.sin(a)))

    pts = [(x0 + cut, y1)]
    pts += arc(x1 - r, y1 - r, 90, 0)
    pts += arc(x1 - r, y0 + r, 0, -90)
    pts += arc(x0 + r, y0 + r, -90, -180)
    pts += [(x0, y1 - cut)]
    return pts


def draw_key(ax, cx, cy, w, h, cells, label=None, label_fs=7, show_empty=False,
             numbers=False, fs_num=6, z=3, fc=C_KEY, ec=C_KEY_EDGE, lw=0.9):
    ax.add_patch(Polygon(key_outline(cx, cy, w, h), closed=True, fc=fc, ec=ec, lw=lw,
                         zorder=z))
    n = len(cells)
    for i, (dots, color) in enumerate(cells):
        ccx = cx + (i - (n - 1) / 2) * CELL_S
        draw_cell(ax, ccx, cy, dots, color=color, show_empty=show_empty,
                  numbers=numbers and n == 1, fs=fs_num, z=z + 1)
    if label:
        ax.text(cx, cy - h / 2 - 1.8, label, ha="center", va="top", fontsize=label_fs,
                color=C_NOTE)


def callout(ax, x, y, n, r=4.2, fs=10):
    ax.add_patch(Circle((x, y), r, fc=C_BAD, ec="white", lw=1.3, zorder=30))
    ax.text(x, y - 0.1, str(n), ha="center", va="center", fontsize=fs, color="white",
            fontweight="bold", zorder=31)


def arrow(ax, p1, p2, color=C_TEXT, lw=1.4, ms=13, z=8, cs="arc3", style="-|>"):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle=style, mutation_scale=ms, color=color,
                                 lw=lw, zorder=z, connectionstyle=cs, shrinkA=0, shrinkB=0))


def dim(ax, p1, p2, text, tx=None, ty=None, fs=8, color="#333333", rot=0):
    ax.annotate("", xy=p1, xytext=p2,
                arrowprops=dict(arrowstyle="<->", color=color, lw=0.8, shrinkA=0,
                                shrinkB=0, mutation_scale=8))
    mx = (p1[0] + p2[0]) / 2 if tx is None else tx
    my = (p1[1] + p2[1]) / 2 if ty is None else ty
    ax.text(mx, my, text, ha="center", va="center", fontsize=fs, color=color, rotation=rot,
            bbox=dict(fc="white", ec="none", pad=0.6, alpha=0.9), zorder=12)


def note(ax, xy, xytext, text, fs=9, color=C_TEXT, ha="left", va="center"):
    ax.annotate(text, xy=xy, xytext=xytext, fontsize=fs, color=color, ha=ha, va=va,
                arrowprops=dict(arrowstyle="-", color="#666666", lw=0.8, shrinkA=3,
                                shrinkB=1), zorder=15)


def bubble(ax, x, y, text, fc="white", ec="#333333", fs=10, color=C_TEXT, weight="normal"):
    ax.text(x, y, text, ha="center", va="center", fontsize=fs, color=color,
            fontweight=weight, zorder=10,
            bbox=dict(boxstyle="round,pad=0.55", fc=fc, ec=ec, lw=1.2))


def box(ax, x, y, w, h, text, fc="white", ec="#333333", fs=10, weight="normal",
        color=C_TEXT, lw=1.3):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h,
                                boxstyle="round,pad=0,rounding_size=2.5",
                                fc=fc, ec=ec, lw=lw, zorder=3))
    ax.text(x, y, text, ha="center", va="center", fontsize=fs, color=color,
            fontweight=weight, zorder=4, linespacing=1.35)


def slide(ax, cx, cy, w, labels, name, pos=0, h=8):
    ax.add_patch(FancyBboxPatch((cx - w / 2, cy - h / 2), w, h,
                                boxstyle="round,pad=0,rounding_size=3",
                                fc="#A9B3BD", ec="#59636D", lw=0.9, zorder=4))
    seg = w / len(labels)
    kx = cx - w / 2 + seg * (pos + 0.5)
    ax.add_patch(FancyBboxPatch((kx - seg * 0.38, cy - h / 2 + 1), seg * 0.76, h - 2,
                                boxstyle="round,pad=0,rounding_size=2",
                                fc="#3E4A56", ec="none", zorder=5))
    for i, lab in enumerate(labels):
        ax.text(cx - w / 2 + seg * (i + 0.5), cy - h / 2 - 2.0, lab, ha="center", va="top",
                fontsize=7, color=C_NOTE)
    ax.text(cx, cy + h / 2 + 2.3, name, ha="center", va="bottom", fontsize=8.5,
            color=C_TEXT, fontweight="bold")


def knob(ax, cx, cy, r, name):
    ax.add_patch(Circle((cx, cy), r, fc="#59636D", ec="#2F363D", lw=1, zorder=4))
    for a in np.linspace(0, 2 * np.pi, 24, endpoint=False):
        ax.plot([cx + (r - 1.2) * np.cos(a), cx + r * np.cos(a)],
                [cy + (r - 1.2) * np.sin(a), cy + r * np.sin(a)],
                color="#2F363D", lw=0.6, zorder=5)
    a = np.radians(120)
    ax.plot([cx, cx + (r - 2) * np.cos(a)], [cy, cy + (r - 2) * np.sin(a)], color="white",
            lw=1.8, zorder=6, solid_capstyle="round")
    ax.text(cx, cy + r + 2.3, name, ha="center", va="bottom", fontsize=8.5, color=C_TEXT,
            fontweight="bold")


def speaker(ax, cx, cy, r, name="Speaker"):
    ax.add_patch(Circle((cx, cy), r, fc="#D8CFBD", ec="#8C7B65", lw=1, zorder=4))
    for gx in np.arange(-r, r + 0.1, 3.2):
        for gy in np.arange(-r, r + 0.1, 3.2):
            if gx * gx + gy * gy < (r - 2.2) ** 2:
                ax.add_patch(Circle((cx + gx, cy + gy), 0.8, fc="#5A4E3E", ec="none",
                                    zorder=5))
    if name:
        ax.text(cx, cy - r - 1.5, name, ha="center", va="top", fontsize=7.5, color=C_NOTE)


def check_button(ax, cx, cy, r=10, fs=9):
    ax.add_patch(Circle((cx, cy), r, fc=C_CHECK, ec="#145A32", lw=1.3, zorder=4))
    ax.add_patch(Circle((cx, cy), r * 0.72, fc=shade(C_CHECK, 0.85), ec="#145A32", lw=0.8,
                        zorder=5))
    ax.text(cx, cy, "CHECK", ha="center", va="center", fontsize=fs, color="white",
            fontweight="bold", zorder=6)


def jumbo_cell(ax, cx, cy, up, pitch=J_PITCH, r=J_CAP_D / 2, numbers=False, fs=7,
               up_colors=None, z=4, notch=True):
    fw = pitch + 2 * r + 1.5 * r
    fh = 2 * pitch + 2 * r + 1.5 * r
    ax.add_patch(FancyBboxPatch((cx - fw / 2, cy - fh / 2), fw, fh,
                                boxstyle=f"round,pad=0,rounding_size={0.5 * r}",
                                fc="#E3DACB", ec="#8C7B65", lw=1, zorder=z))
    if notch:
        x0, y0 = cx - fw / 2 + 0.6, cy + fh / 2 - 0.6
        ax.add_patch(Polygon([(x0, y0), (x0 + 0.6 * r, y0), (x0, y0 - 0.6 * r)],
                             closed=True, fc="#5A4E3E", ec="none", zorder=z + 1))
    on = {int(c) for c in up}
    for n in range(1, 7):
        x, y = dot_xy(cx, cy, n, pitch)
        if n in on:
            c = (up_colors or {}).get(n, C_CAP_UP)
            ax.add_patch(Circle((x, y), r, fc=c, ec=shade(c, 0.55), lw=0.9, zorder=z + 2))
            ax.add_patch(Circle((x - 0.28 * r, y + 0.28 * r), 0.3 * r, fc="white",
                                ec="none", alpha=0.3, zorder=z + 3))
        else:
            ax.add_patch(Circle((x, y), r, fc=C_CAP_FLUSH, ec="#9DB6CC", lw=0.9,
                                zorder=z + 2))
        if numbers:
            dx = -1.45 * r if n <= 3 else 1.45 * r
            ax.text(x + dx, y, str(n), ha="center", va="center", fontsize=fs,
                    color=C_NOTE, zorder=z + 3)
    return fw, fh


def cell_3d(ax, cx, cy, heights, colors, pitch=J_PITCH, r=J_CAP_D / 2, zx=3.0,
            depth=0.5, numbers=True, fs=8):
    """Front-and-above view of the jumbo cell. Heights are exaggerated by zx."""
    hw, hd = pitch / 2 + r + 5, pitch + r + 5
    ax.add_patch(Rectangle((cx - hw, cy - hd * depth), 2 * hw, 2 * hd * depth,
                           fc="#E3DACB", ec="#8C7B65", lw=1, zorder=1))
    ax.add_patch(Rectangle((cx - hw, cy - hd * depth - 4), 2 * hw, 4,
                           fc="#CFC3AE", ec="#8C7B65", lw=1, zorder=1))
    for n in (1, 4, 2, 5, 3, 6):          # back row first so front rows overlap it
        col, row = (0 if n <= 3 else 1), (n - 1) % 3
        x = cx + (col - 0.5) * pitch
        sy = cy + (1 - row) * pitch * depth
        z = heights.get(n, 0.0) * zx
        c = colors.get(n, C_CAP_FLUSH)
        zo = 2 + row * 4
        ax.add_patch(Ellipse((x, sy), 2 * r + 1.0, (2 * r + 1.0) * depth, fc="#9C8E78",
                             ec="none", zorder=zo))
        if z > 0:
            ax.add_patch(Rectangle((x - r, sy), 2 * r, z, fc=shade(c, 0.78), ec="none",
                                   zorder=zo + 1))
            ax.add_patch(Ellipse((x, sy), 2 * r, 2 * r * depth, fc=shade(c, 0.78),
                                 ec="none", zorder=zo + 1))
        ax.add_patch(Ellipse((x, sy + z), 2 * r, 2 * r * depth, fc=c, ec=shade(c, 0.6),
                             lw=0.8, zorder=zo + 2))
        if numbers:
            ax.text(x, sy + z, str(n), ha="center", va="center", fontsize=fs,
                    color="white" if n in colors else "#5D7A93", fontweight="bold",
                    zorder=zo + 3)


# -------------------------------------------------- cross-section geometry
def dome_pts(x0, y0, a=DOT_D / 2, h=DOT_H, n=40):
    R = (a * a + h * h) / (2 * h)
    xs = np.linspace(-a, a, n)
    ys = np.sqrt(np.maximum(R * R - xs ** 2, 0)) - (R - h)
    return list(zip(x0 + xs, y0 + ys))


def key_profile(kt, hw=KEY_W / 2, tf=1.6, skirt_in=4.8, fl=1.0, fl_out=7.4,
                post=2.4, hole=1.6, hole_d=2.0):
    """Section outline of the one-piece key with its top face at y = kt."""
    K = LATCH + PLATE_T
    yb, yf, yu = kt - K - fl, kt - K, kt - tf
    yh = yb + hole_d
    pts = [(-fl_out, yb), (-fl_out, yf), (-hw, yf), (-hw, kt), (hw, kt), (hw, yf),
           (fl_out, yf), (fl_out, yb), (skirt_in, yb), (skirt_in, yu), (post, yu),
           (post, yb), (hole, yb), (hole, yh), (-hole, yh), (-hole, yb), (-post, yb),
           (-post, yu), (-skirt_in, yu), (-skirt_in, yb)]
    return pts, yb, yh


def cap_profile(apex, hw=J_CAP_D / 2, crown=0.6, tf=1.6, skirt_t=1.2, fl=1.0,
                fl_out=7.0, post=2.4, hole=1.6, hole_d=2.0):
    """Section outline of a practice-cell cap with a shallow domed top."""
    K = LATCH + PLATE_T
    R = (hw ** 2 + crown ** 2) / (2 * crown)
    top = [(x, apex - (R - np.sqrt(R * R - x * x))) for x in np.linspace(-hw, hw, 50)]
    yb, yf, yu = apex - K - fl, apex - K, apex - crown - tf
    yh = yb + hole_d
    si = hw - skirt_t
    pts = ([(-fl_out, yb), (-fl_out, yf), (-hw, yf)] + top +
           [(hw, yf), (fl_out, yf), (fl_out, yb), (si, yb), (si, yu), (post, yu),
            (post, yb), (hole, yb), (hole, yh), (-hole, yh), (-hole, yb), (-post, yb),
            (-post, yu), (-si, yu), (-si, yb)])
    return pts, yb, yh


def plate(ax, hole_hw, L=17.0):
    for x0, w in ((-L, L - hole_hw), (hole_hw, L - hole_hw)):
        ax.add_patch(Rectangle((x0, -PLATE_T), w, PLATE_T, fc=C_PLATE, ec="#7A6A55",
                               lw=0.8, zorder=2))


def switch(ax, plunger_top, body_h=9.0, bw=8.5, pw=3.0, pcb_t=1.6, L=17.0):
    bt = SW_BODY_TOP
    ax.add_patch(Rectangle((-bw / 2, bt - body_h), bw, body_h, fc="#7B7F85", ec="#3D4146",
                           lw=0.8, zorder=2))
    ax.add_patch(Rectangle((-pw / 2, bt), pw, plunger_top - bt, fc="#4B4F55", ec="#2A2D31",
                           lw=0.8, zorder=1))
    ax.add_patch(Rectangle((-L, bt - body_h - pcb_t), 2 * L, pcb_t, fc=C_PCB, ec="#1B5E20",
                           lw=0.8, zorder=2))
    for px in (-2.5, 0.0, 2.5):
        ax.add_patch(Rectangle((px - 0.3, bt - body_h - pcb_t - 1.2), 0.6, 1.2,
                               fc="#A0A0A0", ec="none", zorder=1))
    ax.text(0, bt - body_h / 2, "latching\nswitch", ha="center", va="center", fontsize=7,
            color="white", zorder=3, linespacing=1.1)


def key_section(ax, kt, dots_x=(-DOT_S / 2,)):
    plate(ax, hole_hw=KEY_W / 2 + 0.2)
    pts, yb, yh = key_profile(kt)
    switch(ax, yh)
    ax.add_patch(Polygon(pts, closed=True, fc=C_KEY, ec=C_KEY_EDGE, lw=1.0, zorder=3))
    for x0 in dots_x:
        ax.add_patch(Polygon(dome_pts(x0, kt), closed=True, fc=C_DOT, ec="none", zorder=4))
    return yb, yh


def cap_section(ax, apex, raised):
    plate(ax, hole_hw=J_CAP_D / 2 + 0.2)
    pts, yb, yh = cap_profile(apex)
    switch(ax, yh)
    fc = C_CAP_UP if raised else C_CAP_FLUSH
    ax.add_patch(Polygon(pts, closed=True, fc=fc, ec="#0E3A5C", lw=1.0, zorder=3))
    return yb, yh


# ===================================================================== figures
def fig_overview():
    fig = plt.figure(figsize=(14, 14.5))
    title(fig, "Sparsh: board layout with the seven fixes",
          "Top view. The red numbers point to the fixes listed below. "
          "Sizes are starting points for a printed mock-up.")
    ax = fig.add_axes([0.02, 0.30, 0.96, 0.625])
    setup(ax, (-14, 304), (-20, 192))
    W, H = 290, 180
    ax.add_patch(FancyBboxPatch((0, 0), W, H, boxstyle="round,pad=0,rounding_size=10",
                                fc=C_BOARD, ec=C_BOARD_EDGE, lw=2, zorder=1))
    # controls
    ax.add_patch(FancyBboxPatch((10, 128), 270, 42, boxstyle="round,pad=0,rounding_size=5",
                                fc="#E5DDCC", ec="#C2B59E", lw=0.8, zorder=2))
    slide(ax, 36, 147, 24, ["off", "on"], "Power", pos=1)
    slide(ax, 92, 147, 34, ["Learn", "Practice"], "Mode", pos=1)
    slide(ax, 158, 147, 48, ["Mixed", "Letters", "Digits"], "Practice set", pos=0)
    knob(ax, 215, 147, 8, "Volume (new)")
    speaker(ax, 254, 151, 15)
    ax.add_patch(FancyBboxPatch((115.5, 178.4), 9, 3.2, boxstyle="round,pad=0,rounding_size=1.4",
                                fc="#4A4A4A", ec="#2A2A2A", lw=0.8, zorder=3))
    ax.text(120, 183.5, "USB-C charging port (back edge)", ha="center", va="bottom",
            fontsize=8, color=C_NOTE)
    # letters
    X0 = 24
    for letters, y in (("abcdefghij", 110), ("klmnopqrst", 88), ("uvwxyz", 66)):
        for i, ch in enumerate(letters):
            draw_key(ax, X0 + PITCH_X * i, y, KEY_W, KEY_H, [(PAT[ch], C_DOT)], label=ch,
                     label_fs=8)
    ax.text(16, 120, "LETTERS: 26 keys with real-size Braille dots", fontsize=9.5,
            fontweight="bold", color=C_TEXT, va="bottom")
    ax.add_patch(FancyBboxPatch((15, 49.2), 263, 1.8, boxstyle="round,pad=0,rounding_size=0.9",
                                fc="#BFB29B", ec="#8C7B65", lw=0.6, zorder=2))
    ax.text(16, 47.3, "raised ridge between letters and digits", fontsize=7.5,
            color=C_NOTE, va="top", style="italic")
    ax.text(16, 38.5, "DIGITS: 10 keys (same pieces as a-j). Orange = number sign raised on "
            "the board itself, no switch", fontsize=9.5, fontweight="bold", color=C_TEXT,
            va="bottom")
    for i, dg in enumerate(DIGITS):
        kx = 35 + DIGIT_PITCH * i
        draw_cell(ax, kx + NS_DX, 27, NUM_SIGN, color=C_NUM, z=4)
        draw_key(ax, kx, 27, KEY_W, KEY_H, [(PAT[D2L[dg]], C_DOT)], label=dg, label_fs=8)
    # practice
    PX, PY = 232, 86
    fw, fh = jumbo_cell(ax, PX, PY, "12", numbers=True)
    ax.text(PX, PY + fh / 2 + 1.5, "PRACTICE CELL (jumbo)", ha="center", va="bottom",
            fontsize=9.5, fontweight="bold", color=C_TEXT)
    ax.text(PX, PY - fh / 2 - 1.5, "shown: the child has made b", ha="center", va="top",
            fontsize=7.5, color=C_NOTE, style="italic")
    check_button(ax, 269, PY, r=10)
    ax.text(269, PY - 11.5, "new button", ha="center", va="top", fontsize=7.5, color=C_NOTE)
    # callouts
    for (x, y), n in (((9, 27), 1), ((207, 108), 2), ((9, 110), 3), ((207, 70), 4),
                      ((9, 88), 5), ((269, 104), 6), ((280, 158), 7)):
        callout(ax, x, y, n)
    dim(ax, (0, -8), (290, -8), "about 290 mm (close to A4 width)")
    dim(ax, (-8, 0), (-8, 180), "about 180 mm", rot=90)
    ax.text(290, -15.5, "about 30 mm thick (to confirm once the parts are chosen)",
            ha="right", va="center", fontsize=8.5, color=C_NOTE)

    axl = fig.add_axes([0.02, 0.025, 0.96, 0.255])
    setup(axl, (0, 318), (0, 88))
    items = [
        (1, "Digit keys are the a-j pieces. A number sign raised on the board, left of each "
            "digit key, makes 2 read as number sign + b."),
        (2, "The practice cell is a jumbo cell (dots 18 mm apart), so one fingertip presses "
            "one dot. The keys keep real-size dots."),
        (3, "Key dots are low domes at real Braille spacing (1.5 mm wide, 0.7 mm tall, 2.4 mm "
            "apart). A cut corner marks dot 1."),
        (4, "Practice dots start pushed down, flush with the cell. Pressing a dot makes it pop "
            "up, so the letter is raised dots, like paper."),
        (5, "Letter and digit keys still latch, as you designed. The board speaks on every "
            "press, and the dots stay readable both ways."),
        (6, "New CHECK button checks the answer, or repeats the question if the cell is empty. "
            "New volume knob. Switch changes are spoken."),
        (7, "The voice is recorded clips on a microSD card, so the board can speak any "
            "language a teacher records."),
    ]
    for k, (n, text) in enumerate(items):
        y = 80 - k * 11
        callout(axl, 8, y, n)
        axl.text(16, y, text, fontsize=10.5, va="center", color=C_TEXT)
    footer(fig)
    return fig


def draw_slot(ax, kx, ky, dg, label=True, label_fs=9, hole=True):
    """One digit slot: number sign raised on the board + the a-j key in its hole."""
    draw_cell(ax, kx + NS_DX, ky, NUM_SIGN, color=C_NUM, z=4)
    if hole:
        ax.add_patch(Polygon(key_outline(kx, ky, KEY_W + 0.4, KEY_H + 0.4, r=2.0, cut=2.6),
                             closed=True, fc="#3A3A3A", ec="none", zorder=2))
    draw_key(ax, kx, ky, KEY_W, KEY_H, [(PAT[D2L[dg]], C_DOT)],
             label=dg if label else None, label_fs=label_fs)


def fig_digits():
    fig = plt.figure(figsize=(14, 15))
    title(fig, "Fix 1: the number sign is part of the board",
          "Digit keys are the a-j pieces. A number sign (dots 3-4-5-6) raised on the board, "
          "left of each digit key, makes them digits. No switch.")
    # A: before
    axA = fig.add_axes([0.02, 0.665, 0.36, 0.24])
    setup(axA, (-12, 40), (-17, 17))
    for x, lab in ((0, "b key"), (26, "2 key")):
        draw_key(axA, x, 0, KEY_W, KEY_H, [(PAT["b"], C_DOT)], show_empty=True, numbers=True,
                 fs_num=8)
        axA.text(x, -9, lab, ha="center", va="top", fontsize=11, color=C_TEXT)
    axA.text(13, 0, "=", fontsize=30, ha="center", va="center", color=C_BAD, fontweight="bold")
    axA.text(13, 15.5, "PROBLEM: on its own, the 2 key\nfeels exactly like b", ha="center",
             fontsize=12.5, color=C_BAD, fontweight="bold", va="top")
    # B: photo of the slot
    axB = fig.add_axes([0.40, 0.605, 0.58, 0.295])
    photo = os.path.join(HERE, "renders", "slot_2.png")
    if os.path.exists(photo):
        img = plt.imread(photo)
        axB.imshow(img)
        axB.set_xlim(0, img.shape[1])
        axB.set_ylim(img.shape[0], 0)
        pts = np.loadtxt(os.path.join(HERE, "renders", "slot_2_points.txt"))
        for (px, py), (tx, ty), text, col in (
                (pts[0], (150, 70), "number sign: raised on the board,\nno switch", C_NUM),
                (pts[1], (700, 590), "2 key: the same piece as b", C_TEXT)):
            axB.annotate(text, xy=(px, py), xytext=(tx, ty), fontsize=11, color=col,
                         ha="center", va="center", fontweight="bold",
                         bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#999999",
                                   lw=0.8, alpha=0.95),
                         arrowprops=dict(arrowstyle="-", color="#333333", lw=1.0))
    axB.axis("off")
    axB.set_title("SOLUTION: 2 = number sign on the board + b key", fontsize=12.5,
                  color=C_GOOD, fontweight="bold", pad=4)
    # C: the whole digit row
    fig.text(0.03, 0.585, "The digit row on the board (top view). Each digit has its own "
             "number sign.", fontsize=11.5, color=C_TEXT)
    axC = fig.add_axes([0.02, 0.475, 0.96, 0.10])
    setup(axC, (-16, DIGIT_PITCH * 9 + 10), (-13, 10))
    axC.add_patch(FancyBboxPatch((-14.5, -11.5), DIGIT_PITCH * 9 + 23, 20,
                                 boxstyle="round,pad=0,rounding_size=3",
                                 fc=C_BOARD, ec=C_BOARD_EDGE, lw=1, zorder=1))
    for i, dg in enumerate(DIGITS):
        draw_slot(axC, DIGIT_PITCH * i, 0, dg, label_fs=10)
    # D: spacing detail
    fig.text(0.03, 0.445, "Spacing (two slots enlarged)", fontsize=11.5, color=C_TEXT,
             fontweight="bold")
    axD = fig.add_axes([0.02, 0.255, 0.55, 0.185])
    setup(axD, (-14, 35), (-19, 15))
    axD.add_patch(FancyBboxPatch((-13.5, -14.5), 46, 25, boxstyle="round,pad=0,rounding_size=2",
                                 fc=C_BOARD, ec=C_BOARD_EDGE, lw=1, zorder=1))
    draw_slot(axD, 0, 0, "1", label=False)
    draw_slot(axD, DIGIT_PITCH, 0, "2", label=False)
    for x in (1.2, 14.6, 17.0, 23.8):          # dot columns being measured
        axD.plot([x, x], [-2.4, -11.6], color="#555555", lw=0.7, ls=(0, (2, 2)), zorder=11)
    dim(axD, (1.2, -11.0), (14.6, -11.0), "13.4 mm", fs=9)
    dim(axD, (17.0, -11.0), (23.8, -11.0), "6.8", fs=9)
    dim(axD, (0, 12.5), (DIGIT_PITCH, 12.5), "25 mm slot pitch", fs=9)
    axD.text(0, -15.5, "1", ha="center", va="top", fontsize=10, color=C_NOTE)
    axD.text(DIGIT_PITCH, -15.5, "2", ha="center", va="top", fontsize=10, color=C_NOTE)
    fig.text(0.60, 0.435,
             "- The sign sits 6.8 mm from its own key's dots\n"
             "  but 13.4 mm from the key before it, so it\n"
             "  clearly belongs to the key on its right.\n"
             "- Why one sign per digit, not one per row:\n"
             "  in Braille a space ends a number, and the\n"
             "  keys have gaps between them. One sign at\n"
             "  the start would only make the first key a\n"
             "  digit (UEB numeric mode).\n"
             "- The digit row is now about 242 mm long, so\n"
             "  it runs along the bottom of the board.",
             fontsize=10.5, color=C_TEXT, va="top", linespacing=1.4)
    # E: two-step digit practice
    fig.text(0.03, 0.238, "Digit practice in the one practice cell: two steps, like "
             "writing the number sign and then the digit.", fontsize=11.5, color=C_TEXT)
    axD = fig.add_axes([0.03, 0.025, 0.94, 0.205])
    setup(axD, (0, 300), (0, 84))
    bubble(axD, 32, 46, '"Make 2."', fs=12, weight="bold")
    axD.text(32, 34, "board asks", ha="center", va="top", fontsize=10, color=C_NOTE)
    arrow(axD, (50, 46), (72, 46))
    jumbo_cell(axD, 100, 40, NUM_SIGN, pitch=9, r=3,
               up_colors={n: C_NUM for n in (3, 4, 5, 6)}, notch=False)
    axD.text(100, 14, "child raises 3-4-5-6,\npresses CHECK", ha="center", va="top",
             fontsize=10, color=C_TEXT)
    bubble(axD, 100, 72, '"That\'s the number sign.\nNow change it to 2."', fs=10.5)
    arrow(axD, (124, 46), (150, 46))
    jumbo_cell(axD, 178, 40, PAT["b"], pitch=9, r=3, notch=False)
    axD.text(178, 14, "child lowers 3-4-5-6, raises 1-2,\npresses CHECK", ha="center",
             va="top", fontsize=10, color=C_TEXT)
    bubble(axD, 178, 72, '"Correct, 2!"', fs=11, color=C_GOOD, ec=C_GOOD, weight="bold")
    bubble(axD, 260, 44, 'If the child makes b first:\n"Numbers start with\nthe number '
           'sign:\ndots 3, 4, 5, 6."', fs=10, ec=C_BAD)
    footer(fig, "Capitals also need two cells (capital sign, dot 6, then the letter), so the "
                "letter keys show lowercase only and the board says just the letter name.")
    return fig


def fig_size():
    fig = plt.figure(figsize=(14, 11))
    title(fig, "Fix 2: the practice cell is a jumbo cell",
          "Both drawings use the same millimetre scale.")
    finger = dict(fc=C_FINGER, ec="#B9835A", lw=1.2, alpha=0.55, zorder=8)
    # left: real cell
    axL = fig.add_axes([0.03, 0.15, 0.25, 0.70])
    setup(axL, (-12, 12), (-34, 34))
    draw_cell(axL, 0, 0, "123456")
    axL.add_patch(Ellipse((0, 0.5), 13, 16, **finger))
    axL.text(0, 13, "real Braille cell\n3.9 x 6.3 mm", ha="center", va="bottom", fontsize=11,
             color=C_TEXT, fontweight="bold")
    axL.text(0, -12, "one fingertip covers\nall six dots, so a child\ncannot press one dot\n"
             "on its own", ha="center", va="top", fontsize=10.5, color=C_BAD)
    # right: jumbo cell
    axR = fig.add_axes([0.31, 0.15, 0.55, 0.70])
    setup(axR, (-26, 26), (-34, 34))
    for n in range(1, 7):
        x, y = dot_xy(0, 0, n, J_PITCH)
        axR.add_patch(Rectangle((x - 4.25, y - 4.25), 8.5, 8.5, fc="none", ec="#777777",
                                lw=0.9, ls=(0, (3, 2)), zorder=3))
    jumbo_cell(axR, 0, 0, "", numbers=True, fs=10)
    for n in range(1, 7):
        x, y = dot_xy(0, 0, n, J_PITCH)
        axR.add_patch(Rectangle((x - 4.25, y - 4.25), 8.5, 8.5, fc="none", ec="#777777",
                                lw=0.9, ls=(0, (3, 2)), zorder=7))
    x1, y1 = dot_xy(0, 0, 1, J_PITCH)
    axR.add_patch(Ellipse((x1, y1 + 0.5), 13, 16, **finger))
    dim(axR, (-9, 31), (9, 31), "18 mm", fs=10.5)
    dim(axR, (23, 18), (23, 0), "18 mm", rot=90, fs=10.5)
    dim(axR, (9 - 5.5, -29.5), (9 + 5.5, -29.5), "11 mm cap", fs=10.5)
    axR.text(0, 33.8, "jumbo practice cell", ha="center", va="top", fontsize=11,
             color=C_TEXT, fontweight="bold")
    fig.text(0.87, 0.80, "fingertip\n(shown 13 mm wide,\nillustrative)", fontsize=10,
             color="#9A6A45", va="top")
    fig.text(0.87, 0.62, "dashed squares:\n8.5 mm latching\nswitch under\neach dot",
             fontsize=10, color="#555555", va="top")
    fig.text(0.87, 0.44, "dark corner:\nmarks the dot-1\ncorner by touch", fontsize=10,
             color="#555555", va="top")
    fig.text(0.03, 0.115, "The jumbo cell is for forming letters. The 36 keys keep real-size "
             "dots, which is what the child will later read on paper.", fontsize=11.5,
             color=C_TEXT)
    fig.text(0.03, 0.08, "Taptilo, a beginner device, also uses jumbo Braille blocks. 18 mm and "
             "11 mm are starting values to try on a printed mock-up with real children.",
             fontsize=11.5, color=C_TEXT)
    footer(fig)
    return fig


def fig_dots():
    fig = plt.figure(figsize=(14, 11.5))
    title(fig, "Fix 3: key dots are low domes, printed with the key",
          "Your one-piece key stays. The rod becomes a dome the size of a Braille-sign dot.")
    # A: profiles
    axA = fig.add_axes([0.03, 0.56, 0.58, 0.34])
    setup(axA, (-3.5, 22), (-2.6, 5.2))
    axA.add_patch(Rectangle((-3.5, -1.2), 25.5, 1.2, fc=C_KEY, ec=C_KEY_EDGE, lw=0.8))
    axA.text(-3.3, -0.6, "key top", fontsize=9, va="center", color=C_NOTE)
    # rod
    rx = 2.5
    axA.add_patch(Rectangle((rx - 0.75, 0), 1.5, 2.25, fc="#8E9AA6", ec="#4A5A6A", lw=0.8))
    th = np.linspace(0, np.pi, 30)
    axA.add_patch(Polygon(list(zip(rx + 0.75 * np.cos(th), 2.25 + 0.75 * np.sin(th))),
                          closed=True, fc="#8E9AA6", ec="#4A5A6A", lw=0.8))
    axA.plot([rx - 1.3, rx + 1.3], [-0.2, 3.4], color=C_BAD, lw=2.5)
    axA.plot([rx - 1.3, rx + 1.3], [3.4, -0.2], color=C_BAD, lw=2.5)
    axA.text(rx, 4.1, "rod (old idea)\n3 mm tall", ha="center", va="bottom", fontsize=10,
             color=C_BAD, fontweight="bold")
    axA.text(rx, -1.6, "feels unlike Braille;\nthin printed pins can snap off", ha="center",
             va="top", fontsize=9, color=C_BAD)
    # dome
    dx = 10.0
    axA.add_patch(Polygon(dome_pts(dx, 0), closed=True, fc=C_DOT, ec="none"))
    dim(axA, (dx + 1.3, 0), (dx + 1.3, DOT_H), "0.7 mm", tx=dx + 2.6, fs=9)
    dim(axA, (dx - 0.75, 1.15), (dx + 0.75, 1.15), "1.5 mm", ty=1.55, fs=9)
    axA.text(dx, 2.6, "dome (fix)", ha="center", va="bottom", fontsize=10, color=C_GOOD,
             fontweight="bold")
    axA.text(dx, -1.6, "inside the Braille-sign range:\n1.5-1.6 mm wide, 0.6-0.9 mm tall",
             ha="center", va="top", fontsize=9, color=C_TEXT)
    # paper dot
    px = 18.0
    axA.add_patch(Polygon(dome_pts(px, 0, a=0.72, h=0.48), closed=True, fc="#7F8C8D",
                          ec="none"))
    axA.text(px, 2.6, "paper Braille\n(reference)", ha="center", va="bottom", fontsize=10,
             color=C_NOTE, fontweight="bold")
    axA.text(px, -1.6, "1.44 mm wide,\n0.48 mm tall", ha="center", va="top", fontsize=9,
             color=C_NOTE)
    axA.text(9.25, 5.1, "Side view, 10x enlarged", ha="center", va="top", fontsize=10,
             color=C_NOTE)
    # B: key top view
    axB = fig.add_axes([0.64, 0.53, 0.34, 0.37])
    setup(axB, (-10, 10), (-11.5, 11))
    draw_key(axB, 0, 0, KEY_W, KEY_H, [(PAT["b"], C_DOT)], show_empty=True, numbers=True,
             fs_num=9)
    dim(axB, (-1.2, 5.2), (1.2, 5.2), "2.4", fs=8.5)
    dim(axB, (-4.6, 2.4), (-4.6, 0), "2.4", rot=90, fs=8.5)
    dim(axB, (-6, -8.6), (6, -8.6), "12 mm key", fs=8.5)
    dim(axB, (8.2, -7), (8.2, 7), "14 mm", rot=90, fs=8.5)
    axB.text(0, 10.6, "b key, top view (dashed = no dot)", ha="center", va="top", fontsize=10,
             color=C_NOTE)
    # C: one-piece key section
    axC = fig.add_axes([0.03, 0.07, 0.62, 0.42])
    setup(axC, (-17, 28), (-10.2, 3.6))
    pts, yb, yh = key_profile(0.0)
    axC.add_patch(Polygon(pts, closed=True, fc=C_KEY, ec=C_KEY_EDGE, lw=1.1, zorder=3))
    axC.add_patch(Polygon(dome_pts(-DOT_S / 2, 0.0), closed=True, fc=C_KEY, ec=C_KEY_EDGE,
                          lw=1.1, zorder=3))
    axC.add_patch(Rectangle((-16, yb - 1.4), 30, 1.4, fc="#DDDDDD", ec="#999999",
                            hatch="////", lw=0.6, zorder=1))
    axC.text(-15.5, yb - 0.7, "print bed", fontsize=9, va="center", color=C_NOTE, zorder=2)
    note(axC, (-1.2, 0.6), (9, 2.9), "dome dot, printed with the key", fs=10)
    note(axC, (4.0, -0.8), (9, 1.2), "top face, 1.6 mm", fs=10)
    note(axC, (5.4, -3.0), (9, -0.9), "skirt slides in the hole in the top plate", fs=10)
    note(axC, (7.0, -5.0), (9, -2.9), "flange: stops the key being pulled out", fs=10)
    note(axC, (0.0, -4.5), (9, -5.0), "post with a hole for the switch plunger", fs=10)
    note(axC, (-3.0, yb - 0.7), (9, -8.6), "everything starts on the bed: print this way up,\n"
         "no supports, 0.08-0.12 mm layers", fs=10)
    axC.text(-16.5, 3.4, "Cross-section of one key (section through dots 1 and 4)",
             fontsize=10.5, color=C_TEXT, fontweight="bold", va="top")
    # D: notes
    fig.text(0.68, 0.40, "Why a dome:", fontsize=12, fontweight="bold", color=C_TEXT,
             va="top")
    fig.text(0.68, 0.37,
             "- A real dot is under 1 mm tall. A tall rod\n"
             "  would teach a feel the child never meets\n  on paper.\n"
             "- A round top won't dig into a fingertip.\n"
             "- US Braille-sign rules (ANSI A117.1)\n  ask for domed dots of this size.\n\n"
             "Test first:\n"
             "- Print one key early and let a Braille\n  reader feel it.\n"
             "- If the domes feel rough, try a resin\n  print before changing the design.",
             fontsize=10.5, color=C_TEXT, va="top", linespacing=1.35)
    footer(fig)
    return fig


def fig_press_to_raise():
    fig = plt.figure(figsize=(14, 12.5))
    title(fig, "Fix 4: in the practice cell, pressing a dot makes it pop up",
          "Same latching switches as your design. One change: the cell starts with every "
          "dot pushed down, flush with the surface.")
    colors_b = {1: C_CAP_UP, 2: C_CAP_UP}
    axA = fig.add_axes([0.03, 0.50, 0.45, 0.40])
    setup(axA, (-30, 30), (-33, 30))
    cell_3d(axA, 0, 0, {1: 1.0, 2: 1.0, 3: 2.5, 4: 2.5, 5: 2.5, 6: 2.5}, colors_b,
            zx=2.2, depth=0.62)
    axA.text(0, 29, "Your direction: child made b", ha="center", va="top", fontsize=12.5,
             fontweight="bold", color=C_BAD)
    axA.text(0, -24, "The letter is the LOWER dots (1, 2) among higher ones.\n"
             "On paper it is the opposite: the letter is raised.", ha="center", va="top",
             fontsize=10.5, color=C_TEXT)
    axB = fig.add_axes([0.52, 0.50, 0.45, 0.40])
    setup(axB, (-30, 30), (-33, 30))
    cell_3d(axB, 0, 0, {1: LATCH, 2: LATCH}, colors_b, zx=2.2, depth=0.62)
    axB.text(0, 29, "Fix: child made b", ha="center", va="top", fontsize=12.5,
             fontweight="bold", color=C_GOOD)
    axB.text(0, -24, "The letter is the RAISED dots (1, 2) on a flat cell,\n"
             "the same as the b key and paper Braille.", ha="center", va="top",
             fontsize=10.5, color=C_TEXT)
    fig.text(0.5, 0.915, "Front view from above. Heights are drawn about 2x taller so "
             "they show.", ha="center", fontsize=10, color=C_NOTE)
    # mechanism
    fig.text(0.03, 0.455, "How one practice dot works (cross-section)", fontsize=12.5,
             fontweight="bold", color=C_TEXT)
    axC = fig.add_axes([0.03, 0.10, 0.40, 0.34])
    setup(axC, (-17, 17), (-19.5, 6))
    cap_section(axC, 0.0, raised=False)
    axC.text(0, 5.5, "EMPTY: switch latched,\ndot flush with the cell", ha="center", va="top",
             fontsize=11, fontweight="bold", color=C_TEXT)
    axD = fig.add_axes([0.57, 0.10, 0.40, 0.34])
    setup(axD, (-17, 17), (-19.5, 6))
    cap_section(axD, LATCH, raised=True)
    axD.text(0, 5.5, "RAISED: switch released,\ndot stands up", ha="center", va="top",
             fontsize=11, fontweight="bold", color=C_TEXT)
    dim(axD, (8.5, 0), (8.5, LATCH), "d", tx=10.3, fs=10)
    axD.text(10.0, 2.8, "d = latch drop\n(assumed 1.5 mm;\nmeasure the switch)", fontsize=8.5,
             color=C_NOTE, va="bottom")
    axarrow = fig.add_axes([0.43, 0.10, 0.14, 0.34])
    setup(axarrow, (0, 20), (0, 50))
    arrow(axarrow, (2, 32), (18, 32), lw=2, ms=18)
    axarrow.text(10, 34, "press", ha="center", va="bottom", fontsize=11)
    arrow(axarrow, (18, 18), (2, 18), lw=2, ms=18)
    axarrow.text(10, 16, "press again\n(undo)", ha="center", va="top", fontsize=11)
    fig.text(0.03, 0.068, "The board treats a latched dot as empty and a released dot as "
             "raised. Before each question it waits until all six dots are down.",
             fontsize=11.5, color=C_TEXT)
    fig.text(0.03, 0.040, "If you still prefer press-to-lower, only the cap height and one "
             "line of code change.", fontsize=11.5, color=C_TEXT)
    footer(fig, "Concept drawing, not CAD. Switch body and plunger sizes are placeholders "
                "until we measure the real part.")
    return fig


def fig_key_states():
    fig = plt.figure(figsize=(14, 11))
    title(fig, "Fix 5: learning keys still latch, and every press speaks",
          "Your push-on / push-off keys stay. Section through a key (dots 1 and 4 row) "
          "in both positions.")
    axA = fig.add_axes([0.03, 0.31, 0.45, 0.58])
    setup(axA, (-18, 18), (-20, 10.5))
    key_section(axA, LATCH)
    axA.text(0, 10.2, "OFF: switch released,\nkey stands up", ha="center", va="top",
             fontsize=12, fontweight="bold", color=C_TEXT)
    axA.plot([-11, -6], [LATCH, LATCH], color="#777777", lw=0.7, ls=(0, (2, 2)))
    dim(axA, (-10, 0), (-10, LATCH), "d", tx=-11.8, fs=10)
    note(axA, (-1.2, LATCH + 0.6), (4, 5.2), "dots on top", fs=10)
    note(axA, (-14, -1.5), (-16, -6), "board top plate", fs=10)
    note(axA, (-6.8, -3.1), (-16, -9.0), "flange rests\nunder the plate", fs=10)
    axB = fig.add_axes([0.52, 0.31, 0.45, 0.58])
    setup(axB, (-18, 18), (-20, 10.5))
    key_section(axB, 0.0)
    axB.text(0, 10.2, "ON: switch latched,\nkey top flush with the board", ha="center",
             va="top", fontsize=12, fontweight="bold", color=C_TEXT)
    note(axB, (-1.2, 0.6), (3.5, 4.6), "dots still stand 0.7 mm\nabove the board, so the\n"
         "letter stays readable", fs=10)
    note(axB, (5.0, -6.0), (9.5, -9.0), "1 mm gap for\nthe press stroke", fs=10)
    fig.text(0.03, 0.27, "What changes", fontsize=13, fontweight="bold", color=C_TEXT)
    fig.text(0.03, 0.245,
             "- The board speaks the letter on every press, whether the key goes down or "
             "comes back up. The child never needs to know which position a key is in.\n"
             "- Each key slides in a close-fitting hole in the top plate, so pressing near an "
             "edge dot does not tilt or jam it.\n"
             "- The flange is wider than the hole, so a child cannot pull a small key out and "
             "swallow it.\n"
             "- Light reading touch must not press a key. The 8.5 mm switch datasheet allows "
             "up to 3 N to operate it; we test this\n  on the first prototype and add a "
             "stiffer spring if needed.",
             fontsize=11.5, color=C_TEXT, va="top", linespacing=1.55)
    footer(fig, "Concept drawing, not CAD. d (latch drop) is assumed to be 1.5 mm; the "
                "switch and plunger sizes are placeholders until we measure the real part.")
    return fig


def fig_check_flow():
    fig = plt.figure(figsize=(14, 10))
    title(fig, "Fix 6: a CHECK button tells the board the child is finished",
          "Without it, the board would say \"wrong\" after the first dot of a three-dot "
          "letter.")
    ax = fig.add_axes([0.02, 0.06, 0.96, 0.85])
    setup(ax, (0, 312), (0, 182))
    # left: hardware
    jumbo_cell(ax, 42, 128, PAT["e"], pitch=14, r=4.5, numbers=True, fs=8)
    ax.text(42, 156, "practice cell", ha="center", va="bottom", fontsize=11,
            fontweight="bold", color=C_TEXT)
    check_button(ax, 42, 78, r=12, fs=10)
    ax.text(42, 62, "CHECK button (new)\nmomentary switch with a big,\ndished cap that "
            "feels different\nfrom every key and dot", ha="center", va="top", fontsize=10,
            color=C_TEXT, linespacing=1.3)
    ax.text(42, 20, "Controls now:\nPower, Mode, Practice set (yours)\n+ CHECK + volume "
            "knob (new).\nEvery switch change is spoken,\ne.g. \"Practice. Letters only.\"",
            ha="center", va="top", fontsize=9.5, color=C_NOTE, linespacing=1.3)
    # flow
    box(ax, 190, 168, 120, 14, 'Board: "Make b."   (from the chosen practice set)', fs=10.5,
        weight="bold")
    arrow(ax, (190, 161), (190, 152))
    box(ax, 190, 145, 120, 13, "Child raises dots, then presses CHECK", fs=10.5)
    arrow(ax, (190, 138.5), (190, 129))
    box(ax, 190, 122, 64, 13, "Is the cell empty?", fs=10.5, fc=C_DECIDE)
    arrow(ax, (222, 122), (245, 122))
    ax.text(233, 124, "yes", ha="center", va="bottom", fontsize=9.5, color=C_NOTE)
    box(ax, 270, 122, 50, 13, "Repeats the\nquestion", fs=10)
    arrow(ax, (190, 115.5), (190, 106))
    ax.text(192, 111, "no", ha="left", va="center", fontsize=9.5, color=C_NOTE)
    box(ax, 190, 99, 64, 13, "Is the pattern right?", fs=10.5, fc=C_DECIDE)
    # yes branch
    arrow(ax, (158, 99), (130, 99))
    arrow(ax, (130, 99), (130, 84), style="-|>")
    ax.text(144, 101, "yes", ha="center", va="bottom", fontsize=9.5, color=C_NOTE)
    box(ax, 130, 70, 62, 26, '"Correct, b!"\n"Press the dots down\nto clear the cell."',
        fs=10, ec=C_GOOD)
    arrow(ax, (130, 57), (130, 44))
    box(ax, 130, 33, 62, 20, "When all six dots are\ndown, the next question\nstarts by "
        "itself", fs=10)
    # no branch
    arrow(ax, (222, 99), (252, 99))
    arrow(ax, (252, 99), (252, 88), style="-|>")
    ax.text(237, 101, "no", ha="center", va="bottom", fontsize=9.5, color=C_NOTE)
    box(ax, 252, 70, 82, 34, '"You made e.\nRaise dot 2, middle left.\nLower dot 5, '
        'middle right.\nTry again."', fs=10, ec=C_BAD)
    ax.plot([293, 303, 303], [70, 70, 145], color=C_TEXT, lw=1.4, zorder=7)
    arrow(ax, (303, 145), (250, 145))
    ax.text(306, 108, "child fixes it", rotation=90, ha="left", va="center", fontsize=9.5,
            color=C_NOTE)
    arrow(ax, (252, 53), (252, 44))
    box(ax, 252, 31, 82, 24, 'After 3 tries:\n"b is dots 1 and 2,\ntop left and middle '
        'left."', fs=10)
    ax.text(190, 8, "The example cell on the left shows the mistake: the child made e "
            "(dots 1, 5) instead of b (dots 1, 2).", ha="center", fontsize=10,
            color=C_NOTE, style="italic")
    footer(fig, "Concept flow. The exact wording of every message can change; each one "
                "is a recorded clip (see fix 7).")
    return fig


def fig_audio():
    fig = plt.figure(figsize=(14, 9))
    title(fig, "Fix 7: the voice is recorded clips, so any language works",
          "No internet and no text-to-speech. A teacher records the clips, and they are "
          "copied onto a microSD card.")
    ax = fig.add_axes([0.02, 0.05, 0.96, 0.85])
    setup(ax, (0, 300), (0, 160))
    box(ax, 55, 120, 82, 34, "Microcontroller\nreads every key, dot,\nswitch and CHECK",
        fs=11, weight="bold", fc="#EAF2F8")
    box(ax, 168, 120, 74, 34, "DFPlayer Mini\nMP3 player module with\nbuilt-in amplifier",
        fs=11, weight="bold", fc="#EAF2F8")
    arrow(ax, (96, 120), (131, 120))
    ax.text(113.5, 124, 'serial command:\n"play folder 01,\nclip 038"', ha="center",
            va="bottom", fontsize=9.5, color=C_NOTE)
    arrow(ax, (205, 120), (238, 120))
    speaker(ax, 256, 120, 15, name=None)
    ax.text(256, 102, "speaker", ha="center", va="top", fontsize=10.5, color=C_TEXT)
    # SD card
    cx, cy = 168, 62
    card = [(cx - 11, cy - 15), (cx + 11, cy - 15), (cx + 11, cy + 11), (cx + 6, cy + 15),
            (cx - 11, cy + 15)]
    ax.add_patch(Polygon(card, closed=True, fc="#3B3B3B", ec="#1E1E1E", lw=1.2, zorder=3))
    for i in range(5):
        ax.add_patch(Rectangle((cx - 9 + i * 3.6, cy + 7), 2.2, 5, fc="#D4AF37", ec="none",
                               zorder=4))
    ax.text(cx, cy - 3, "microSD", ha="center", va="center", fontsize=10, color="white",
            fontweight="bold", zorder=5)
    arrow(ax, (168, 78), (168, 102))
    ax.text(170, 90, "plugs into the player", ha="left", va="center", fontsize=9.5,
            color=C_NOTE)
    # folder listing
    listing = ("01  English\n"
               "      001  \"a\"   ...   036  \"zero\"\n"
               "      037  \"Make a.\"   038  \"Make b.\"  ...\n"
               "      ...  \"Correct, b!\"   \"You made e.\"\n"
               "      ...  \"Raise dot 2, middle left.\"\n"
               "02  Hindi        (same list, recorded in Hindi)\n"
               "03  any language a teacher records")
    ax.text(196, 72, "On the card: one folder per language", fontsize=11, fontweight="bold",
            color=C_TEXT, va="bottom")
    ax.text(196, 69, listing, fontsize=9.5, family="monospace", color=C_TEXT, va="top",
            linespacing=1.5,
            bbox=dict(boxstyle="round,pad=0.6", fc="#FBFAF7", ec="#BBBBBB"))
    ax.text(8, 78, "How it works", fontsize=12, fontweight="bold", color=C_TEXT, va="bottom")
    ax.text(8, 75,
            "- Each message is one short clip, recorded\n"
            "  on a phone by a teacher or parent.\n"
            "- About 200 clips per language (my estimate):\n"
            "  36 names, 36 \"Make ...\", 36 \"Correct, ...\",\n"
            "  36 \"You made ...\", 36 answers, 12 dot hints,\n"
            "  plus mode names and a few others.\n"
            "- The player holds up to 255 clips per folder.\n"
            "- Teacher setting: hold CHECK while switching\n"
            "  on to step through the languages.",
            fontsize=10.5, color=C_TEXT, va="top", linespacing=1.45)
    footer(fig, "Concept diagram. Clip numbers and folder names are examples. The DFPlayer "
                "limits are from its datasheet.")
    return fig


def main():
    figures = [
        ("00_overview_layout.png", fig_overview),
        ("01_digit_keys.png", fig_digits),
        ("02_practice_cell_size.png", fig_size),
        ("03_key_dots.png", fig_dots),
        ("04_practice_press_to_raise.png", fig_press_to_raise),
        ("05_learning_key_states.png", fig_key_states),
        ("06_check_button_flow.png", fig_check_flow),
        ("07_voice_and_language.png", fig_audio),
    ]
    pdf_path = os.path.join(HERE, "Sparsh_fixes_concept.pdf")
    with PdfPages(pdf_path) as pdf:
        for name, make in figures:
            fig = make()
            fig.savefig(os.path.join(OUT, name), dpi=130, facecolor="white")
            pdf.savefig(fig, facecolor="white")
            plt.close(fig)
            print("wrote", name)
        # photo pages made by make_key_photos.py (run that script first)
        for name in ("08_all_36_key_pieces.png", "09_key_piece_anatomy.png"):
            path = os.path.join(OUT, name)
            if not os.path.exists(path):
                print("missing", name, "- run make_key_photos.py first")
                continue
            img = plt.imread(path)
            h, w = img.shape[:2]
            fig = plt.figure(figsize=(14, 14 * h / w))
            ax = fig.add_axes([0, 0, 1, 1])
            ax.imshow(img)
            ax.axis("off")
            pdf.savefig(fig, facecolor="white", dpi=150)
            plt.close(fig)
            print("added", name, "to the PDF")
    print("wrote", os.path.basename(pdf_path))


if __name__ == "__main__":
    main()
