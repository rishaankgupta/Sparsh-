#!/usr/bin/env python3
"""
Preview images of the Sparsh v2.1 CAD (reads out/stl, out/ref, out/assembly.json,
out/sections.json and out/parts.json). A small numpy z-buffer renderer, so it needs only
numpy + matplotlib.

Run after sparsh_cad.py:  python render_cad.py [views] [sections] [parts] [guides]
-> out/preview/*.png
"""
import json
import os
import struct
import textwrap
import time

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Polygon as MplPolygon  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
STL = os.path.join(OUT, "stl")
PRE = os.path.join(OUT, "preview")
os.makedirs(PRE, exist_ok=True)

COL = {"shell": (0.90, 0.87, 0.80), "frame": (0.80, 0.71, 0.56), "sheet": (0.97, 0.95, 0.90),
       "sign": (0.92, 0.50, 0.12), "key": (0.62, 0.74, 0.88), "cap": (0.20, 0.45, 0.72),
       "check": (0.25, 0.65, 0.40), "vol": (0.55, 0.40, 0.78), "slider": (0.80, 0.30, 0.55),
       "pcb": (0.20, 0.50, 0.25), "switch_body": (0.30, 0.30, 0.33),
       "actuator": (0.58, 0.58, 0.62), "module": (0.15, 0.35, 0.62),
       "battery": (0.55, 0.58, 0.66), "speaker": (0.22, 0.22, 0.25),
       "splice": (0.68, 0.64, 0.56), "logo": (0.13, 0.25, 0.45)}
LABEL = {"sheet": "top sheet", "frame": "frame", "shell": "bottom case", "key": "keys",
         "cap": "practice caps", "check": "CHECK cap", "vol": "volume buttons",
         "slider": "slider caps", "pcb": "circuit boards", "switch_body": "switch bodies",
         "actuator": "switch plungers", "module": "modules", "battery": "battery",
         "speaker": "speaker", "splice": "splice bars"}
LIFT = {"shell": 0.0, "splice": 0.3, "battery": 0.3, "speaker": 0.5, "pcb": 0.6,
        "switch_body": 0.6, "actuator": 0.6, "module": 0.6, "frame": 1.8, "sheet": 3.0,
        "key": 3.9, "cap": 3.9, "check": 3.9, "vol": 0.0, "slider": 3.9}
SIDEWAYS = {"vol": 1.4}                 # side buttons explode outwards (+x), not up
MOVING = ("key", "cap", "check", "vol", "slider")


def load_stl(name):
    base = OUT if name.startswith("ref/") else STL
    with open(os.path.join(base, name + ".stl"), "rb") as f:
        f.read(80)
        n = struct.unpack("<I", f.read(4))[0]
        data = np.frombuffer(f.read(n * 50), dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"),
                                                              ("a", "<u2")]))
    return data["v"].reshape(n, 3, 3).astype(np.float64)


def colour_signs(t, c, lay, z_min, dx=0.0, dy=0.0):
    """Number signs are domes on the top sheet. Colour only the dome triangles orange, and
    the logo dark blue, so they stand out in the pictures (the real sheet is one colour,
    unless you change filament for the top layers; see the README)."""
    cen = t.mean(axis=1)
    for sx, sy, w, h in lay["signs"]:
        m = ((np.abs(cen[:, 0] - sx - dx) < w / 2 + 0.1) & (np.abs(cen[:, 1] - sy - dy) < h / 2 + 0.1)
             & (cen[:, 2] > z_min))
        c[m] = COL["sign"]
    lx, lb, ly = lay["controls"]["logo"]
    m = ((np.abs(cen[:, 0] - lx - dx) < 19.0) & (cen[:, 1] - dy > ly - 4.5)
         & (cen[:, 1] - dy < lb + 8.5) & (cen[:, 2] > z_min))
    c[m] = COL["logo"]


def scene(explode=0.0, skip=()):
    """All parts in assembled position. Bought parts come from out/ref/*.stl (placeholder
    blocks with datasheet sizes)."""
    lay = json.load(open(os.path.join(OUT, "assembly.json")))
    top = lay["board"][2]
    cache, tris, cols = {}, [], []
    for inst in lay["instances"]:
        if inst["cat"] in skip:
            continue
        if inst["stl"] not in cache:
            cache[inst["stl"]] = load_stl(inst["stl"])
        t = cache[inst["stl"]].copy()
        if "flip_z" in inst:              # the frame is stored upside down for printing
            t[..., 1] *= -1               # undo the 180-degree turn about x (a rotation,
            t[..., 2] = inst["flip_z"] - t[..., 2]   # so the winding stays outward)
        if inst.get("rot") == "y90":      # volume caps: print +z becomes +x (out of the edge)
            t = np.stack([t[..., 2], t[..., 1], -t[..., 0]], axis=-1)
        t = t + np.array(inst["t"])
        c = np.tile(COL[inst["cat"]], (len(t), 1))
        if inst["cat"] == "sheet":
            colour_signs(t, c, lay, top + 0.02)
        t[..., 2] += explode * LIFT[inst["cat"]]
        t[..., 0] += explode * SIDEWAYS.get(inst["cat"], 0.0)
        tris.append(t)
        cols.append(c)
    return np.concatenate(tris), np.concatenate(cols), lay


def view_axes(az, el):
    a, e = np.radians(az), np.radians(el)
    f = -np.array([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)])
    r = np.cross(f, [0, 0, 1.0])
    r /= np.linalg.norm(r)
    return f, r, np.cross(r, f)


def zoom_box(az, el, lo, hi):
    """Screen window that shows the 3D box lo..hi (for close-ups)."""
    _, r, u = view_axes(az, el)
    cs = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1])
                   for z in (lo[2], hi[2])])
    return (cs @ r).min(), (cs @ r).max(), (cs @ u).min(), (cs @ u).max()


def render(tris, cols, az, el, W, H, margin=0.04, zoom=None, light=(-0.45, -0.55, 0.70)):
    f, r, u = view_axes(az, el)
    P = tris.reshape(-1, 3)
    sx, sy, sz = P @ r, P @ u, P @ f
    if zoom is None:
        x0, x1, y0, y1 = sx.min(), sx.max(), sy.min(), sy.max()
    else:
        x0, x1, y0, y1 = zoom
    scale = min(W * (1 - 2 * margin) / (x1 - x0), H * (1 - 2 * margin) / (y1 - y0))
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    px = (W / 2 + (sx - cx) * scale).reshape(-1, 3)
    py = (H / 2 - (sy - cy) * scale).reshape(-1, 3)
    pz = sz.reshape(-1, 3)
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    nl = np.linalg.norm(n, axis=1)
    ok = nl > 1e-12
    n[ok] /= nl[ok, None]
    front = (n @ f) < 0
    L = np.array(light) / np.linalg.norm(light)
    shade = 0.38 + 0.62 * np.clip(n @ L, 0, 1)
    shade = shade + 0.12 * np.clip(n @ np.array([0.6, -0.3, 0.4]), 0, 1)
    rgb = np.clip(cols * shade[:, None], 0, 1)
    zb = np.full((H, W), np.inf)
    img = np.ones((H, W, 3))
    nbuf = np.zeros((H, W, 3))
    inside = ((px.max(1) >= 0) & (px.min(1) <= W - 1) & (py.max(1) >= 0) & (py.min(1) <= H - 1))
    for i in np.nonzero(ok & front & inside)[0]:
        xs, ys, zs = px[i], py[i], pz[i]
        ix0, ix1 = max(int(np.floor(xs.min())), 0), min(int(np.ceil(xs.max())), W - 1)
        iy0, iy1 = max(int(np.floor(ys.min())), 0), min(int(np.ceil(ys.max())), H - 1)
        if ix0 > ix1 or iy0 > iy1:
            continue
        gx, gy = np.meshgrid(np.arange(ix0, ix1 + 1) + 0.5, np.arange(iy0, iy1 + 1) + 0.5)
        d = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
        if abs(d) < 1e-12:
            continue
        w0 = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / d
        w1 = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / d
        w2 = 1 - w0 - w1
        m = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
        if not m.any():
            continue
        z = w0 * zs[0] + w1 * zs[1] + w2 * zs[2]
        sub = zb[iy0:iy1 + 1, ix0:ix1 + 1]
        m &= z < sub
        sub[m] = z[m]
        img[iy0:iy1 + 1, ix0:ix1 + 1][m] = rgb[i]
        nbuf[iy0:iy1 + 1, ix0:ix1 + 1][m] = n[i]
    # outline where depth or normal jumps
    hit = np.isfinite(zb)
    zf = np.where(hit, zb, zb[hit].max() + 50 if hit.any() else 0)
    edge = np.zeros((H, W), bool)
    for dy, dx in ((0, 1), (1, 0)):
        both = hit & np.roll(np.roll(hit, dy, 0), dx, 1)
        dz = np.abs(zf - np.roll(np.roll(zf, dy, 0), dx, 1))
        dn = 1 - (nbuf * np.roll(np.roll(nbuf, dy, 0), dx, 1)).sum(2)
        edge |= (dz > 1.5 / scale * 3) | ((dn > 0.35) & both)   # no outlines in empty space
    img[edge] = img[edge] * 0.45

    def project(p):
        p = np.atleast_2d(np.asarray(p, float))
        return np.stack([W / 2 + (p @ r - cx) * scale, H / 2 - (p @ u - cy) * scale], 1)

    render.project = project
    return img


def closeup(tris, cols, az, el, lo, hi, W, H, light=(-0.45, -0.55, 0.70)):
    return render(tris, cols, az, el, W, H, margin=0.02, zoom=zoom_box(az, el, lo, hi),
                  light=light)


def fig_assembled(tris, cols):
    t0 = time.time()
    img = render(tris, cols, 25, 48, 2000, 1130)
    fig = plt.figure(figsize=(20, 12.5), dpi=100)
    ax = fig.add_axes([0, 0, 1, 0.904])
    ax.imshow(img)
    ax.axis("off")
    fig.text(0.015, 0.975, "Sparsh v2.1 CAD: assembled board", fontsize=24, fontweight="bold",
             va="top")
    fig.text(0.015, 0.94, "277 x 161 mm, 12.5 mm thick (14.2 mm to the tops of the key dots). "
             "Orange = the 10 number signs, dark blue = the logo; both are printed on the top "
             "sheet.", fontsize=15, color="#444", va="top")
    fig.savefig(os.path.join(PRE, "cad_assembled.png"), facecolor="white")
    plt.close(fig)
    print(f"assembled view {time.time() - t0:.0f}s")


def fig_exploded(tris, cols):
    t0 = time.time()
    img = render(tris, cols, 25, 30, 2000, 1250)
    fig = plt.figure(figsize=(20, 14), dpi=100)
    ax = fig.add_axes([0, 0, 1, 0.893])
    ax.imshow(img)
    ax.axis("off")
    fig.text(0.015, 0.975, "Sparsh v2.1 CAD: exploded view (bottom to top)", fontsize=24,
             fontweight="bold", va="top")
    fig.text(0.015, 0.94, "Bottom case -> battery, speaker, charger, amplifier, headphone jack "
             "-> circuit boards (green) with switches and modules -> frame (tan, rests on the "
             "boards)\n-> top sheet (number signs and logo printed on it) -> keys, practice caps, "
             "CHECK, sliders. The two volume buttons (purple) come out of the right edge.",
             fontsize=14, color="#444", va="top", linespacing=1.4)
    fig.savefig(os.path.join(PRE, "cad_exploded.png"), facecolor="white")
    plt.close(fig)
    print(f"exploded view {time.time() - t0:.0f}s")


def fig_sections():
    secs = json.load(open(os.path.join(OUT, "sections.json")))
    order = ["sheet", "frame", "shell", "key", "cap", "check", "vol", "slider", "pcb",
             "switch_body", "actuator", "module", "battery", "speaker", "splice"]
    fig = plt.figure(figsize=(20, 23.5), dpi=100)
    fig.text(0.015, 0.99, "Sparsh v2.1 CAD: cross-sections (real geometry, cut from the CAD model)",
             fontsize=22, fontweight="bold", va="top")
    fig.text(0.015, 0.974, "All sizes in mm. Horizontal: position along the board; vertical: "
             "height above the table.", fontsize=13, color="#444", va="top")
    panels = [("digit_row_y15", "Through the 1, 2 and 3 digit keys (y = 15 mm). The small bumps "
               "left of each key are number-sign dots, printed on the top sheet (no switch)",
               (0, 75), (-1, 16), [0.03, 0.775, 0.94, 0.14]),
              ("letters_row_y98", "Through the a-d keys (y = 98 mm), looking from the front",
               (0, 75), (-1, 16), [0.03, 0.59, 0.94, 0.14]),
              ("column_x33", "Through the b, l and v keys and the battery bay (x = 33 mm), "
               "looking from the right", (0, 161), (-1, 16), [0.03, 0.425, 0.94, 0.13]),
              ("practice_x213", "Through the practice cell's left column (x = 213 mm). "
               "Dots shown raised (switch released, 1 mm proud); a pressed-down dot sits flush",
               (40, 110), (-1, 16), [0.03, 0.235, 0.94, 0.14]),
              ("jack_y34", "Headphone jack (y = 34 mm): on its own small board, collar flush "
               "with the right edge", (240, 279), (-1, 16), [0.03, 0.03, 0.455, 0.16]),
              ("volume_y100", "Louder button (y = 100 mm): cap through the right wall onto a "
               "right-angle switch", (240, 279), (-1, 16), [0.515, 0.03, 0.455, 0.16])]
    for key, title, xl, yl, rect in panels:
        ax = fig.add_axes(rect)
        polys = sorted(secs[key], key=lambda p: order.index(p["cat"]) if p["cat"] in order else 0)
        for p in polys:
            pts = np.array(p["pts"])
            if len(pts) < 3:
                continue
            c = (1, 1, 1) if p["hole"] else COL.get(p["cat"], (0.7, 0.7, 0.7))
            ax.add_patch(MplPolygon(pts, closed=True, fc=c, ec="#333333", lw=0.5,
                                    zorder=3 if p["hole"] else 2))
        ax.set_xlim(*xl)
        ax.set_ylim(*yl)
        ax.set_aspect("equal")
        ax.set_title(title, fontsize=14 if rect[2] > 0.5 else 12.5, loc="left", wrap=True)
        ax.axhline(12.5, color="#C0392B", lw=0.8, ls="--")
        ax.text(xl[0] + 0.5, 14.6, "board top 12.5 mm", color="#C0392B", fontsize=10)
        ax.grid(alpha=0.25)
    handles = [plt.Rectangle((0, 0), 1, 1, fc=COL[k], ec="#333") for k in order]
    fig.legend(handles, [LABEL[k] for k in order], loc="upper left", ncol=8, fontsize=12.5,
               frameon=False, bbox_to_anchor=(0.03, 0.962))
    fig.savefig(os.path.join(PRE, "cad_sections.png"), facecolor="white")
    plt.close(fig)
    print("sections done")


def fig_parts():
    t0 = time.time()
    info = json.load(open(os.path.join(OUT, "parts.json")))
    lay = json.load(open(os.path.join(OUT, "assembly.json")))
    show = ["top_sheet_left", "top_sheet_right", "SIGN_CLOSEUP", "frame_left", "frame_right",
            "shell_left", "shell_right", "key_b", "key_q", "practice_cap", "check_cap",
            "slider_cap", "volume_cap_quieter", "volume_cap_louder", "splice_bar", "LOGO_CLOSEUP"]
    if "top_sheet" in info:               # one-piece build (SPLIT = False)
        show = ["top_sheet", "SIGN_CLOSEUP", "frame", "shell"] + show[7:]
    show = [s for s in show if s in info or s.endswith("_CLOSEUP")]
    fig = plt.figure(figsize=(20, 19), dpi=100)
    fig.text(0.015, 0.99, "Every printed part (as exported, in print orientation)", fontsize=22,
             fontweight="bold", va="top")
    fig.text(0.015, 0.962, "PETG. Quantities are per board. All 26 letter keys share one shape; "
             "a-j are printed twice because they are also the digit keys. Grams are for a "
             "solid print (real prints with infill weigh less).", fontsize=14, color="#444",
             va="top")
    cols_n = 4
    sheet_name = "top_sheet_left" if "top_sheet_left" in info else "top_sheet"
    for k, name in enumerate(show):
        r, c = divmod(k, cols_n)
        ax = fig.add_axes([0.012 + c * 0.247, 0.715 - r * 0.232, 0.232, 0.17])
        if name.endswith("_CLOSEUP"):
            t = load_stl(sheet_name)     # face up, sheet underside at z = 0
            col = np.tile(COL["sheet"], (len(t), 1))
            colour_signs(t, col, lay, 3.02)
            if name == "SIGN_CLOSEUP":
                img = closeup(t, col, 30, 40, (29.0, 7.0, 0.0), (53.0, 23.0, 3.7), 600, 420)
                title = ("number signs (part of the top sheet)   x10\n4 domes each (dots "
                         "3-4-5-6), same size as the key dots\nprint: with the sheet; fine "
                         "layers for its top 1 mm")
            else:
                img = closeup(t, col, 20, 45, (25.0, 117.0, 0.0), (67.0, 143.0, 3.7), 600, 420)
                title = ("logo (part of the top sheet)   x1\n\"Sparsh\" raised 0.5 mm, and "
                         "s-p-a-r-s-h in real-size Braille\nprint: with the sheet; dark blue "
                         "only in the picture")
            ax.imshow(img)
            ax.axis("off")
            ax.set_title(title, fontsize=11.5, loc="left", linespacing=1.3)
            continue
        t = load_stl(name)
        img = render(t, np.tile((0.70, 0.78, 0.88), (len(t), 1)), 30, 40, 600, 420, margin=0.06)
        ax.imshow(img)
        ax.axis("off")
        d = info[name]
        ax.set_title(f"{name}   x{d['qty']}\n{d['size_mm'][0]} x {d['size_mm'][1]} x "
                     f"{d['size_mm'][2]} mm, {d['grams_petg']} g solid\nprint: {d['note']}",
                     fontsize=11.5, loc="left", linespacing=1.3)
    fig.savefig(os.path.join(PRE, "cad_printed_parts.png"), facecolor="white")
    plt.close(fig)
    print(f"parts sheet {time.time() - t0:.0f}s")


def badge(ax, x, y, n, fs=13, r=17):
    ax.add_patch(plt.Circle((x, y), r, fc="#C0392B", ec="white", lw=2, zorder=20))
    ax.text(x, y, str(n), ha="center", va="center", fontsize=fs, color="white",
            fontweight="bold", zorder=21)


def legend_column(fig, x0, y0, items, fs=12.5, wrap=50, gap_pt=9):
    """Numbered list; the vertical step is measured from the real line count."""
    H_pt = fig.get_figheight() * 72
    title_h = fs * 1.35 / H_pt
    line_h = (fs - 1.5) * 1.3 / H_pt
    y = y0
    for n, title, text in items:
        fig.text(x0, y, f"{n}", fontsize=fs - 1, color="white", fontweight="bold", va="top",
                 ha="center", bbox=dict(boxstyle="circle,pad=0.25", fc="#C0392B", ec="none"))
        fig.text(x0 + 0.018, y + 0.001, title, fontsize=fs, fontweight="bold", va="top")
        lines = textwrap.wrap(text, wrap)
        fig.text(x0 + 0.018, y - title_h, "\n".join(lines), fontsize=fs - 1.5, va="top",
                 color="#333", linespacing=1.3)
        y -= title_h + line_h * len(lines) + gap_pt / H_pt
    return y


def tag(ax, proj, target, label_at, text, fs=12):
    """Red label at the 3D point label_at, with a line to the 3D point target."""
    t, q = proj(target)[0], proj(label_at)[0]
    ax.annotate(text, xy=(t[0], t[1]), xytext=(q[0], q[1]), fontsize=fs, ha="center",
                va="center", color="white", fontweight="bold", zorder=30,
                bbox=dict(boxstyle="round,pad=0.25", fc="#C0392B", ec="none"),
                arrowprops=dict(arrowstyle="-", color="#C0392B", lw=1.4))


def fig_controls_guide():
    """Outside view: every control the child or teacher uses, numbered."""
    t0 = time.time()
    tris, cols, lay = scene(0.0)
    c = lay["controls"]
    top = lay["board"][2] + 0.9
    W, H = 1500, 1000
    img = render(tris, cols, 0, 62, W, H, margin=0.03)
    proj = render.project
    fig = plt.figure(figsize=(22, 19), dpi=100)
    ax = fig.add_axes([0.0, 0.50, 0.66, 0.44])
    ax.imshow(img)
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.axis("off")
    fig.text(0.012, 0.99, "Sparsh v2.1: the controls, and how a child uses them", fontsize=24,
             fontweight="bold", va="top")
    fig.text(0.012, 0.967, "Rendered from the CAD. Orange = number signs (dots printed on the "
             "board), dark blue = the logo. Pink = sliders, purple = volume buttons, green = "
             "CHECK.", fontsize=14, color="#444", va="top")
    s = {n: (x, y) for n, x, y, k, L in c["sliders"]}
    vy = sum(v[2] for v in c["volume"]) / len(c["volume"])
    gx, gb, gy = c["logo"]
    pts = [(1, (s["power"][0], s["power"][1] + 10, top)),
           (2, (s["mode"][0], s["mode"][1] + 10, top)),
           (3, (s["set"][0], s["set"][1] + 10, top)),
           (4, (c["volume"][0][1] + 3.0, vy, 7.0)),
           (5, (c["check"][0], c["check"][1] - 17, top)),
           (6, (c["practice"][0] - 23, c["practice"][1] + 22, top)),
           (7, (12.0, 110.0, top)),
           (8, (11.2, 4.0, top)),
           (9, (c["speaker"][0], c["speaker"][1] + 17, top)),
           (10, (c["usb"][0] + 3, c["usb"][1] + 6, 6.0)),
           (11, (c["jack"][0] + 3, c["jack"][1], c["jack"][2])),
           (12, (150.0, 38.0, top)),
           (13, (9.0, 156.0, top)),
           (14, (gx + 25.0, gb + 3.0, top))]
    for n, p in pts:
        px, py = proj(p)[0]
        badge(ax, px, py, n)
    items = [
        (1, "Power slider (raised ring around it)", "Slide right = ON (one raised bar marks "
            "that end); the board says \"Sparsh on\". Slide left = OFF: the battery is "
            "disconnected from the circuit."),
        (2, "Mode slider", "Left = Learn (1 bar). Right = Practice (2 bars). The board says "
            "the new mode."),
        (3, "Practice-set slider", "Left = mixed (1 bar), middle = letters only (2 bars, in "
            "front of the slot), right = digits only (3 bars). Used in Practice mode."),
        (4, "Volume buttons (right edge)", "The front button, with one raised bar, is "
            "quieter. The back one, with a raised cross (+), is louder."),
        (5, "CHECK button", "Practice: press when the letter is done. With an empty cell it "
            "repeats the question. Hold 2 s to skip. Learn mode: repeats the last key."),
        (6, "Practice cell (raised border)", "All six dots start flush. Press a dot once: it "
            "pops up 1 mm and is part of the letter. Press it again: it goes back down. The "
            "border's cut corner is the dot-1 corner. (Drawn with all dots up.)"),
        (7, "Letter keys a-z", "Press: the board says the letter, and the key springs back. "
            "Each key's cut corner is its dot-1 corner, so a key fits only one way."),
        (8, "Digit keys + number signs", "The digit keys are the same pieces as a-j. Left of "
            "each one, the number sign is four dots printed on the board itself: nothing to "
            "press, no switch."),
        (9, "Speaker", "Under the round holes. It goes quiet when headphones are plugged in."),
        (10, "USB-C charging (right edge)", "A normal phone charger, with the power slider on "
             "or off."),
        (11, "Headphone jack (right edge)", "Near the front, so the cable goes straight to "
             "the child and never lies across the keys."),
        (12, "Ridge", "A raised line across the board. Letters are behind it, digits in "
             "front of it."),
        (13, "Cut corner of the board", "At the back left: tells which way round the board "
             "is."),
        (14, "Logo", "\"Sparsh\" for sighted people, and the same name in Braille under it, "
             "so the child can read it too."),
    ]
    legend_column(fig, 0.685, 0.94, items, fs=13, wrap=50, gap_pt=10)

    sg = lay["signs"]
    lx = [x for _, x, _, _, _ in c["sliders"]]
    panels = [
        ("Digit row (8): the number signs are dots printed on the board", 0, 55,
         (0.0, 2.0, 9.0), (60.0, 34.0, 14.5),
         [((sg[1][0] + 1.2, sg[1][1] + 2.4, 13.2), (sg[1][0] - 4.0, 30.0, 12.5), "number sign"),
          ((46.0, 22.0, 13.5), (55.0, 30.0, 12.5), "digit key 2 (= b)")]),
        ("Top row: power (1), mode (2), practice set (3)", 0, 70,
         (86.0, 106.0, 9.0), (158.0, 134.0, 13.5),
         [((lx[0] - 6.7, 120.0, 12.5), (lx[0] - 6.7, 131.0, 12.5), "OFF"),
          ((lx[0] + 6.7, 120.0, 13.0), (lx[0] + 6.7, 131.0, 12.5), "ON"),
          ((lx[1] - 7.2, 120.0, 13.0), (lx[1] - 7.2, 131.0, 12.5), "Learn"),
          ((lx[1] + 7.0, 120.0, 13.0), (lx[1] + 7.0, 131.0, 12.5), "Practice"),
          ((lx[2] - 8.2, 120.0, 13.0), (lx[2] - 8.7, 109.0, 12.5), "mixed"),
          ((lx[2], 114.8, 13.0), (lx[2], 109.0, 12.5), "letters"),
          ((lx[2] + 8.8, 120.0, 13.0), (lx[2] + 9.0, 109.0, 12.5), "digits")]),
        ("Practice cell (6): the border's cut corner matches the keys and the board", 0, 60,
         (198.0, 44.0, 9.0), (272.0, 112.0, 14.5),
         [((207.0, 98.0, 13.1), (214.0, 108.5, 12.5), "cut corner = dot 1")]),
        ("The logo (14): the name in print and in Braille", 0, 65,
         (gx - 21.0, gy - 5.0, 9.0), (gx + 21.0, gb + 10.0, 13.5),
         [((gx - 12.0, gb + 4.0, 13.0), (gx - 26.0, gb + 9.0, 12.5), "print"),
          ((gx - 14.5, gy + 2.4, 13.2), (gx - 26.0, gy - 3.0, 12.5), "Braille")]),
        ("Right edge, front to back: headphone jack (11), quieter and louder (4), USB-C (10)",
         58, 16, (226.0, 16.0, 0.0), (281.0, 128.0, 14.0),
         [((c["jack"][0] + 0.3, c["jack"][1], c["jack"][2]),
           (c["jack"][0] + 6.0, c["jack"][1], 21.0), "headphones")] +
         [((v[1] + 1.2, v[2], v[3] + 0.6), (v[1] + 6.0, v[2] + dy, 21.0), v[0])
          for v, dy in zip(c["volume"], (-4.0, 4.0))] +
         [((c["usb"][0] + 0.3, c["usb"][1], c["usb"][2]),
           (c["usb"][0] + 6.0, c["usb"][1] + 6.0, 21.0), "USB-C")]),
    ]
    boxes = [[0.012, 0.335, 0.315, 0.13], [0.342, 0.335, 0.315, 0.13],
             [0.012, 0.175, 0.315, 0.13], [0.342, 0.175, 0.315, 0.13],
             [0.012, 0.012, 0.645, 0.135]]
    for k, (title, az, el, lo, hi, marks) in enumerate(panels):
        wide = boxes[k][2] > 0.5
        light = (0.55, -0.45, 0.70) if wide else (-0.45, -0.55, 0.70)
        im = closeup(tris, cols, az, el, lo, hi, 2800 if wide else 1400, 560, light=light)
        pr = render.project
        a2 = fig.add_axes(boxes[k])
        a2.imshow(im)
        a2.set_xlim(0, im.shape[1])
        a2.set_ylim(im.shape[0], 0)
        a2.axis("off")
        a2.set_title(title, fontsize=14, loc="left")
        for target, label_at, text in marks:
            tag(a2, pr, target, label_at, text)
    fig.savefig(os.path.join(PRE, "guide_controls.png"), facecolor="white")
    plt.close(fig)
    print(f"controls guide {time.time() - t0:.0f}s")


def fig_inside_guide():
    """Inside view (sheet, frame, keys and caps taken off), plus the frame in place."""
    t0 = time.time()
    tris, cols, lay = scene(0.0, skip=("sheet", "frame") + MOVING)
    c = lay["controls"]
    W, H = 1500, 1000
    img = render(tris, cols, 0, 58, W, H, margin=0.03)
    proj = render.project
    fig = plt.figure(figsize=(22, 16), dpi=100)
    ax = fig.add_axes([0.0, 0.42, 0.66, 0.51])
    ax.imshow(img)
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.axis("off")
    fig.text(0.012, 0.99, "Sparsh v2.1: inside the case (top sheet, frame and keys taken off)",
             fontsize=24, fontweight="bold", va="top")
    fig.text(0.012, 0.962, "Green = circuit boards, dark blue = bought modules, grey = "
             "switches. Bought parts are drawn as blocks with their datasheet sizes.",
             fontsize=14, color="#444", va="top")
    bx, by = c["battery"]
    p0 = c["pico"]
    d0 = c["dfp"]
    pts = [(1, (bx + 34.2, by + 22.7, 7.8)),
           (2, (91.5, 126.0, 4.6)),
           (3, ((p0[0] + p0[2]) / 2, (p0[1] + p0[3]) / 2, 8.7)),
           (4, ((d0[0] + d0[2]) / 2, (d0[1] + d0[3]) / 2, 8.1)),
           (5, (c["charger"][0], c["charger"][1], 4.2)),
           (6, (c["speaker"][0], c["speaker"][1], 8.4)),
           (7, ((c["amp"][0] + c["amp"][2]) / 2, (c["amp"][1] + c["amp"][3]) / 2, 4.9)),
           (8, (61.5, 76.0, 4.6)),
           (9, (108.5, 15.0, 4.6)),
           (10, (240.0, 52.0, 4.6)),
           (11, (c["jack"][0] - 9.0, c["jack"][1], 9.0)),
           (12, (205.0, 152.0, 4.5)),
           (13, (140.0, 140.0, 5.6))]
    for n, p in pts:
        px, py = proj(p)[0]
        badge(ax, px, py, n)
    items = [
        (1, "Battery bay", "A new BIS-registered LiPo cell (504060 size: 62 x 40 x 5 mm, "
            "protection board built in) on a foam pad in a walled bay. The frame's solid slab "
            "(14) covers it, so a hand on the board can't press the cell."),
        (2, "Controls board", "Carries the three slide switches and the Pico (3). The "
            "frame leaves a pocket free at its right end for small parts."),
        (3, "Raspberry Pi Pico", "The brain: reads every key, dot and switch and decides what "
            "to say. Soldered flat onto the controls board."),
        (4, "DFPlayer Mini + microSD", "Plays the recorded voice clips. Sits on the letters "
            "board. The Pico cuts its power in sleep."),
        (5, "USB-C charger (TP4056 type)", "Against the right wall, port through the wall. "
            "Set to 0.5 A; charging stops below 0 or above 45 degrees C (sensor on the cell)."),
        (6, "Speaker", "28 mm, 8 ohm, in a printed cup under the grille. The frame clamps "
            "its rim."),
        (7, "Amplifier (PAM8302 module)", "Drives the speaker. It gets its sound through a "
            "contact in the headphone jack, so plugging in headphones cuts it off."),
        (8, "Letters board", "26 tactile switches, one under each letter key."),
        (9, "Digits board", "10 tactile switches. No cut-outs: the number signs are on the "
            "top sheet."),
        (10, "Practice + CHECK board", "6 latching switches under the big dots, the CHECK "
             "switch, and the two sideways volume switches at its right edge."),
        (11, "Headphone jack", "On its own small board in a printed cradle, held down by the "
             "frame. A second contact tells the Pico headphones are in, so it caps the "
             "volume."),
        (12, "Posts and screws", "Every board sits on posts. About 30 M2 x 10 screws go in "
             "from below and clamp case, board, frame and sheet together."),
        (13, "Splice bars", "Only for the two-half print: they join the case halves from the "
             "inside."),
        (14, "Frame (picture below)", "Printed upside down. It rests on the boards between "
             "every key, so pressing on the board pushes on the boards and posts, never on "
             "a switch. It also covers the battery bay, clamps the speaker and holds the "
             "charger down."),
    ]
    legend_column(fig, 0.685, 0.93, items, fs=13, wrap=50, gap_pt=12)

    tris2, cols2, _ = scene(0.0, skip=("sheet",) + MOVING)
    img2 = render(tris2, cols2, 0, 58, 1800, 1040, margin=0.03)
    pr = render.project
    a2 = fig.add_axes([0.0, 0.01, 0.66, 0.38])
    a2.imshow(img2)
    a2.set_xlim(0, img2.shape[1])
    a2.set_ylim(img2.shape[0], 0)
    a2.axis("off")
    a2.set_title("14  The frame in place (top sheet and keys still off)", fontsize=15,
                 loc="left", fontweight="bold")
    for target, label_at, text in (
            ((bx + 34.2, by + 18.0, 9.5), (bx + 34.2, by + 36.0, 9.5), "slab over the battery"),
            ((23.5, 54.0, 9.5), (52.0, 36.0, 9.5), "rests on the boards between keys"),
            ((c["speaker"][0] - 13.0, c["speaker"][1], 9.5), (212.0, 150.0, 9.5),
             "clamps the speaker")):
        tag(a2, pr, target, label_at, text)
    fig.savefig(os.path.join(PRE, "guide_inside.png"), facecolor="white")
    plt.close(fig)
    print(f"inside guide {time.time() - t0:.0f}s")


def main():
    import sys
    only = sys.argv[1:]
    if not only or "views" in only:
        tris, cols, _ = scene(0.0)
        print(f"{len(tris)} triangles")
        fig_assembled(tris, cols)
        tris_e, cols_e, _ = scene(12.0)
        fig_exploded(tris_e, cols_e)
    if not only or "sections" in only:
        fig_sections()
    if not only or "parts" in only:
        fig_parts()
    if not only or "guides" in only:
        fig_controls_guide()
        fig_inside_guide()


if __name__ == "__main__":
    main()
