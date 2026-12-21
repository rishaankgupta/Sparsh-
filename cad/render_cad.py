#!/usr/bin/env python3
"""
Preview images of the Sparsh CAD (reads out/stl, out/assembly.json, out/sections.json).
A small numpy z-buffer renderer, so it needs only numpy + matplotlib.

Run after sparsh_cad.py:  python render_cad.py   -> out/preview/*.png
"""
import json
import os
import struct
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

COL = {"shell": (0.93, 0.90, 0.84), "plate": (0.96, 0.94, 0.89), "key": (0.62, 0.74, 0.88),
       "sign": (0.90, 0.55, 0.20), "cap": (0.20, 0.45, 0.72), "check": (0.25, 0.65, 0.40),
       "cover": (0.80, 0.80, 0.80), "pcb": (0.20, 0.50, 0.25), "battery": (0.55, 0.58, 0.65),
       "speaker": (0.25, 0.25, 0.28), "switch": (0.35, 0.35, 0.38),
       "slider": (0.75, 0.30, 0.55), "splice": (0.70, 0.66, 0.58),
       "module": (0.15, 0.35, 0.60)}
LIFT = {"shell": 0, "cover": 1.2, "pcb": 0.6, "switch": 0.6, "module": 0.6, "plate": 2.2,
        "key": 3.2, "cap": 3.2, "check": 3.2, "slider": 3.2, "battery": 0.3, "speaker": 0.9,
        "splice": 0.3}


def load_stl(name):
    base = OUT if name.startswith("ref/") else STL
    with open(os.path.join(base, name + ".stl"), "rb") as f:
        f.read(80)
        n = struct.unpack("<I", f.read(4))[0]
        data = np.frombuffer(f.read(n * 50), dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"),
                                                              ("a", "<u2")]))
    return data["v"].reshape(n, 3, 3).astype(np.float64)


def box_tris(x0, y0, z0, x1, y1, z1):
    v = np.array([[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0],
                  [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]])
    f = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5),
         (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]
    return v[np.array(f)]


def cyl_tris(cx, cy, r, z0, z1, n=40):
    a = np.linspace(0, 2 * np.pi, n + 1)
    tris = []
    for i in range(n):
        p0 = (cx + r * np.cos(a[i]), cy + r * np.sin(a[i]))
        p1 = (cx + r * np.cos(a[i + 1]), cy + r * np.sin(a[i + 1]))
        tris += [[(cx, cy, z1), (*p0, z1), (*p1, z1)], [(cx, cy, z0), (*p1, z0), (*p0, z0)],
                 [(*p0, z0), (*p1, z0), (*p1, z1)], [(*p0, z0), (*p1, z1), (*p0, z1)]]
    return np.array(tris, dtype=float)


def scene(explode=0.0, skip=()):
    """All parts in assembled position. The bought parts come from out/stl/ref/*.stl
    (simple placeholder blocks). The number signs are part of the shell; their tops are
    coloured orange here only so you can see them."""
    lay = json.load(open(os.path.join(OUT, "assembly.json")))
    cache, tris, cols = {}, [], []
    for inst in lay["instances"]:
        if inst["cat"] in skip:
            continue
        if inst["stl"] not in cache:
            cache[inst["stl"]] = load_stl(inst["stl"])
        t = cache[inst["stl"]].copy()
        if "flip_z" in inst:              # plates are stored face-down for printing
            t[..., 1] *= -1               # undo the 180-degree turn about x (a rotation,
            t[..., 2] = inst["flip_z"] - t[..., 2]   # so the winding stays outward)
        t = t + np.array(inst["t"])
        c = np.tile(COL[inst["cat"]], (len(t), 1))
        if inst["cat"] == "shell":
            cen = t.mean(axis=1)
            for sx, sy, w, h in lay["signs"]:
                m = ((np.abs(cen[:, 0] - sx) < w / 2 + 0.1) & (np.abs(cen[:, 1] - sy) < h / 2 + 0.1)
                     & (cen[:, 2] > 11.0))
                c[m] = COL["sign"]
        t[..., 2] += explode * LIFT[inst["cat"]]
        tris.append(t)
        cols.append(c)
    return np.concatenate(tris), np.concatenate(cols), lay


def render(tris, cols, az, el, W, H, margin=0.04, zoom=None, light=(-0.45, -0.55, 0.70)):
    a, e = np.radians(az), np.radians(el)
    f = -np.array([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)])
    r = np.cross(f, [0, 0, 1.0])
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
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
    keep = np.nonzero(ok & front)[0]
    for i in keep:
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
        dz = np.abs(zf - np.roll(np.roll(zf, dy, 0), dx, 1))
        dn = 1 - (nbuf * np.roll(np.roll(nbuf, dy, 0), dx, 1)).sum(2)
        edge |= (dz > 1.5 / scale * 3) | (dn > 0.35)
    img[edge] = img[edge] * 0.45

    def project(p):
        p = np.atleast_2d(np.asarray(p, float))
        return np.stack([W / 2 + (p @ r - cx) * scale, H / 2 - (p @ u - cy) * scale], 1)

    render.project = project
    return img


def fig_assembled(tris, cols):
    t0 = time.time()
    img = render(tris, cols, 25, 48, 2000, 1250)
    fig = plt.figure(figsize=(20, 12.5), dpi=100)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.imshow(img)
    ax.axis("off")
    fig.text(0.015, 0.975, "Sparsh CAD: assembled board", fontsize=24, fontweight="bold",
             va="top")
    fig.text(0.015, 0.94, "277 x 161 mm, 12.5 mm thick (14.2 mm to the tops of the key dots). "
             "Rendered from the exported STL files.", fontsize=15, color="#444", va="top")
    fig.savefig(os.path.join(PRE, "cad_assembled.png"), facecolor="white")
    plt.close(fig)
    print(f"assembled view {time.time() - t0:.0f}s")


def fig_exploded(tris, cols):
    t0 = time.time()
    img = render(tris, cols, 25, 30, 2000, 1400)
    fig = plt.figure(figsize=(20, 14), dpi=100)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.imshow(img)
    ax.axis("off")
    fig.text(0.015, 0.975, "Sparsh CAD: exploded view (bottom to top)", fontsize=24,
             fontweight="bold", va="top")
    fig.text(0.015, 0.94, "Bottom case (with the 10 number-sign pillars) -> battery, speaker, "
             "charger, jack, volume wheel -> circuit boards (green) -> battery cover -> "
             "top plate -> keys, sliders, practice caps, CHECK", fontsize=14.5, color="#444",
             va="top")
    fig.savefig(os.path.join(PRE, "cad_exploded.png"), facecolor="white")
    plt.close(fig)
    print(f"exploded view {time.time() - t0:.0f}s")


def fig_sections():
    secs = json.load(open(os.path.join(OUT, "sections.json")))
    order = ["plate", "shell", "key", "cap", "slider", "pcb", "switch", "module", "battery",
             "speaker", "cover", "splice"]
    fig = plt.figure(figsize=(20, 19), dpi=100)
    fig.text(0.015, 0.99, "Sparsh CAD: cross-sections (real geometry, cut from the STEP model)",
             fontsize=22, fontweight="bold", va="top")
    panels = [("digit_row_y15", "Through the 1, 2 and 3 digit keys (y = 15 mm). The number "
               "signs are pillars of the bottom case (beige), coming up through the plate",
               (0, 75), (-1, 16), [0.03, 0.72, 0.94, 0.20]),
              ("letters_row_y98", "Through the a-d keys (y = 98 mm), looking from the front",
               (0, 75), (-1, 16), [0.03, 0.50, 0.94, 0.21]),
              ("column_x33", "Through the b, l and v keys (x = 33 mm), looking from the right",
               (0, 161), (-1, 16), [0.03, 0.28, 0.94, 0.19]),
              ("practice_x213", "Through the practice cell's left column (x = 213 mm)",
               (40, 110), (-1, 16), [0.03, 0.03, 0.94, 0.22])]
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
        ax.set_title(title, fontsize=14, loc="left")
        ax.set_xlabel("mm")
        ax.axhline(12.5, color="#C0392B", lw=0.8, ls="--")
        ax.text(xl[0] + 0.5, 12.8, "board top 12.5 mm", color="#C0392B", fontsize=10)
        ax.grid(alpha=0.25)
    handles = [plt.Rectangle((0, 0), 1, 1, fc=COL[k]) for k in order]
    fig.legend(handles, order, loc="upper right", ncol=12, fontsize=12, frameon=False,
               bbox_to_anchor=(0.99, 0.968))
    fig.savefig(os.path.join(PRE, "cad_sections.png"), facecolor="white")
    plt.close(fig)
    print("sections done")


def fig_parts():
    info = json.load(open(os.path.join(OUT, "parts.json")))
    show = ["top_plate_left", "top_plate_right", "shell_left", "shell_right", "key_b", "key_q",
            "SIGN_CLOSEUP", "practice_cap", "check_cap", "slider_cap", "battery_cover",
            "splice_bar"]
    show = [s for s in show if s in info or s == "SIGN_CLOSEUP"]
    fig = plt.figure(figsize=(20, 14), dpi=100)
    fig.text(0.015, 0.985, "Every printed part (as exported, in print orientation)", fontsize=22,
             fontweight="bold", va="top")
    fig.text(0.015, 0.955, "PETG. Quantities are per board. All 26 letter keys share the key "
             "shape; a-j are printed twice because they are also the digit keys.",
             fontsize=14, color="#444", va="top")
    cols_n = 4
    for k, name in enumerate(show):
        r, c = divmod(k, cols_n)
        ax = fig.add_axes([0.012 + c * 0.247, 0.63 - r * 0.30, 0.232, 0.225])
        if name == "SIGN_CLOSEUP":          # one number-sign pillar, cut out of shell_left
            t = load_stl("shell_left")
            inside = ((t[..., 0] > 30) & (t[..., 0] < 43) & (t[..., 1] > 6) & (t[..., 1] < 24)
                      & (t[..., 2] > 1.5))
            t = t[inside.all(axis=1)]
            img = render(t, np.tile((0.90, 0.62, 0.35), (len(t), 1)), 30, 40, 600, 420,
                         margin=0.06)
            ax.imshow(img)
            ax.axis("off")
            ax.set_title("number sign (part of shell_left / right)   x10\n4.6 x 8.4 mm pillar, "
                         "10.9 mm tall, domes on top\nprint: with the shell (fine top layers)",
                         fontsize=11.5, loc="left", linespacing=1.3)
            continue
        t = load_stl(name)
        img = render(t, np.tile((0.70, 0.78, 0.88), (len(t), 1)), 30, 40, 600, 420, margin=0.06)
        ax.imshow(img)
        ax.axis("off")
        d = info[name]
        note = d["note"].split(".")[0]
        ax.set_title(f"{name}   x{d['qty']}\n{d['size_mm'][0]} x {d['size_mm'][1]} x "
                     f"{d['size_mm'][2]} mm, {d['grams_petg']} g solid\nprint: {note}",
                     fontsize=11.5, loc="left", linespacing=1.3)
    fig.savefig(os.path.join(PRE, "cad_printed_parts.png"), facecolor="white")
    plt.close(fig)
    print("parts sheet done")


def badge(ax, x, y, n, fs=13, r=17):
    ax.add_patch(plt.Circle((x, y), r, fc="#C0392B", ec="white", lw=2, zorder=20))
    ax.text(x, y, str(n), ha="center", va="center", fontsize=fs, color="white",
            fontweight="bold", zorder=21)


def legend_column(fig, x0, y0, items, fs=12.5, wrap=50, gap_pt=9):
    """Numbered list; the vertical step is measured from the real line count."""
    import textwrap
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


def fig_controls_guide():
    """Outside view: every control the child or teacher uses, numbered."""
    t0 = time.time()
    tris, cols, lay = scene(0.0)
    c = lay["controls"]
    W, H = 1500, 1020
    img = render(tris, cols, 0, 62, W, H, margin=0.03)
    proj = render.project
    fig = plt.figure(figsize=(22, 15.2), dpi=100)
    ax = fig.add_axes([0.0, 0.33, 0.66, 0.605])
    ax.imshow(img)
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.axis("off")
    fig.text(0.012, 0.99, "Sparsh: the controls, and how a child uses them", fontsize=24,
             fontweight="bold", va="top")
    fig.text(0.012, 0.958, "Rendered from the CAD. Orange = number signs (part of the case). "
             "Pink = the three sliders.", fontsize=14, color="#444", va="top")
    top = 13.4
    s = {n: (x, y) for n, x, y, k, L in c["sliders"]}
    pts = [
        (1, (s["power"][0], s["power"][1] + 9, top)),
        (2, (s["mode"][0], s["mode"][1] + 9, top)),
        (3, (s["set"][0], s["set"][1] + 9, top)),
        (4, (c["volume"][0] + 2, c["volume"][1], 8.0)),
        (5, (c["check"][0], c["check"][1] - 16, top)),
        (6, (c["practice"][0] - 22, c["practice"][1] + 22, top)),
        (7, (14.0 - 2, 98.0 + 12, top)),
        (8, (11.2, 15.0 - 10, top)),
        (9, (c["speaker"][0], c["speaker"][1] + 17, top)),
        (10, (c["usb"][0], c["usb"][1] + 3, 6.0)),
        (11, (c["jack"][0], c["jack"][1] + 3, 6.0)),
        (12, (8.0, 155.0, top)),
    ]
    for n, p in pts:
        px, py = proj(p)[0]
        badge(ax, px, py, n)
    items = [
        (1, "Power slider", "Right = ON (1 dot marks it), and the board says \"Sparsh on\". "
            "Left = OFF: cuts the battery. A groove ring marks this slider."),
        (2, "Mode slider", "Left = Learn (1 dot). Right = Practice (2 dots). The board says "
            "the new mode."),
        (3, "Practice-set slider", "Left = mixed (1 dot), middle = letters (2 dots), right = "
            "digits (3 dots). Used in Practice mode."),
        (4, "Volume wheel (right edge)", "Roll its edge with a thumb. It sticks out only "
            "0.8 mm, so it isn't turned by accident."),
        (5, "CHECK button", "Practice: press when the letter is done. Empty cell: repeats the "
            "question. Hold 2 s: skips it. Learn: repeats the last key."),
        (6, "Practice cell", "Press a dot once: it pops up (part of the letter). Press it "
            "again: it goes back down."),
        (7, "Letter keys a-z", "Press: the board says the letter, and the key springs back. "
            "Each key's cut corner is its dot-1 corner."),
        (8, "Digit keys + number signs", "Same pieces as a-j. The orange number sign is part "
            "of the board: it can't be pressed and needs no switch."),
        (9, "Speaker", "Under the round holes."),
        (10, "USB-C charging (back edge)", "A normal phone charger. The board says "
             "\"charging\" if it's on."),
        (11, "Headphone jack (back edge)", "Plug in headphones and the speaker goes quiet."),
        (12, "Cut corner of the board", "At the back left: tells which way round the board "
             "is."),
    ]
    legend_column(fig, 0.685, 0.93, items, fs=12.5, wrap=54)

    # top-row close-up: the three sliders and their touch dots
    img3 = render(tris, cols, 0, 75, 3600, 2400, margin=0.01)
    pr3 = render.project
    (ax0, ay0), (ax1, ay1) = pr3([(88.0, 133.0, 12.5), (172.0, 107.0, 12.5)])
    ax3 = fig.add_axes([0.675, 0.03, 0.31, 0.26])
    ax3.imshow(img3[int(ay0):int(ay1), int(ax0):int(ax1)])
    ax3.axis("off")
    ax3.set_title("Top row close-up: power (1), mode (2), practice set (3)", fontsize=14,
                  loc="left")

    # edge close-ups
    for k, (az, el, cen, half, title) in enumerate((
            (180, 8, (c["usb"][0] + 33, c["usb"][1], 6.0), 50, "Back edge: USB-C (10) and "
             "headphone jack (11)"),
            (90, 8, (c["volume"][0], c["volume"][1], 6.0), 45, "Right edge: volume wheel (4)"))):
        img2 = render(tris, cols, az, el, 3000, 700, margin=0.01)
        pr = render.project
        cx, cy = pr(cen)[0]
        h2 = half * (3000 / 290.0) * 1.0
        x0, x1 = int(max(cx - h2, 0)), int(min(cx + h2, 3000))
        y0, y1 = int(max(cy - h2 * 0.32, 0)), int(min(cy + h2 * 0.32, 700))
        ax2 = fig.add_axes([0.012 + k * 0.33, 0.03, 0.31, 0.26])
        ax2.imshow(img2[y0:y1, x0:x1])
        ax2.axis("off")
        ax2.set_title(title, fontsize=14, loc="left")
        marks = ([("USB-C", (c["usb"][0], c["usb"][1], c["usb"][2])),
                  ("jack", (c["jack"][0], c["jack"][1], c["jack"][2]))] if k == 0 else
                 [("wheel", (c["volume"][0], c["volume"][1], c["volume"][2] + 1.2))])
        for label, p in marks:
            qx, qy = pr(p)[0]
            ax2.annotate(label, xy=(qx - x0, qy - y0), xytext=(qx - x0, 18),
                         fontsize=13, ha="center", va="top", color="white", fontweight="bold",
                         bbox=dict(boxstyle="round,pad=0.25", fc="#C0392B", ec="none"),
                         arrowprops=dict(arrowstyle="-", color="#C0392B", lw=1.5))
    fig.savefig(os.path.join(PRE, "guide_controls.png"), facecolor="white")
    plt.close(fig)
    print(f"controls guide {time.time() - t0:.0f}s")


def fig_inside_guide():
    """Inside view (top plate, keys and caps removed): what each internal part does."""
    t0 = time.time()
    tris, cols, lay = scene(0.0, skip=("plate", "key", "cap", "check", "slider"))
    c = lay["controls"]
    W, H = 1500, 1000
    img = render(tris, cols, 0, 58, W, H, margin=0.03)
    proj = render.project
    fig = plt.figure(figsize=(22, 14.2), dpi=100)
    ax = fig.add_axes([0.0, 0.02, 0.66, 0.92])
    ax.imshow(img)
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.axis("off")
    fig.text(0.012, 0.99, "Sparsh: inside the case (top plate and keys taken off)", fontsize=24,
             fontweight="bold", va="top")
    fig.text(0.012, 0.958, "Green = circuit boards, dark blue = bought modules, grey = switches. "
             "These bought parts are placeholder blocks until the real parts are measured.",
             fontsize=14, color="#444", va="top")
    bx, by = c["battery"]
    pts = [
        (1, (bx + 35, by + 23, 9.5)),
        (2, (120.0, 112.0, 6.0)),
        (3, ((c["mcu"][0] + c["mcu"][2]) / 2, (c["mcu"][1] + c["mcu"][3]) / 2, 10.0)),
        (4, ((c["dfp"][0] + c["dfp"][2]) / 2, (c["dfp"][1] + c["dfp"][3]) / 2, 9.0)),
        (5, (c["usb"][0], c["usb"][1] - 16, 5.0)),
        (6, (c["jack"][0], c["jack"][1] - 10, 9.5)),
        (7, (c["volume"][0] - 4, c["volume"][1], 9.5)),
        (8, (c["speaker"][0], c["speaker"][1], 9.5)),
        (9, (60.0, 76.0, 9.0)),
        (10, (100.0, 15.0, 9.0)),
        (11, (230.0, 52.0, 9.0)),
        (12, (36.2, 15.0, 13.5)),
        (13, (140.0, 140.0, 6.0)),
    ]
    for n, p in pts:
        px, py = proj(p)[0]
        badge(ax, px, py, n)
    items = [
        (1, "Battery bay + cover", "A new LiPo pouch cell with its own protection board sits in a "
            "walled bay under a screwed-on cover, so no key or screw can press on it."),
        (2, "Controls board", "Small circuit board for the three slide switches. It also "
            "carries the brain (3) and the voice player (4)."),
        (3, "Microcontroller", "Reads every key, dot and switch and decides what to say. "
            "Board not chosen yet (space for about 35 x 18 mm)."),
        (4, "DFPlayer Mini", "Plays the recorded voice clips from its microSD card and drives "
            "the speaker."),
        (5, "USB-C charger module", "TP4056 type, about 28 x 17 mm. A printed wall behind it "
            "takes the push when a cable goes in."),
        (6, "Headphone jack", "PJ-320A type. Sits on two rails with a stop behind it; a rib on "
            "the top plate holds it down."),
        (7, "Volume dial", "16 mm wheel pot. Its holder is rough until the real part is "
            "measured."),
        (8, "Speaker", "30 mm speaker in a cup, under the grille holes."),
        (9, "Letters board", "26 key switches under the letter keys."),
        (10, "Digits board", "10 key switches, with cut-outs for the number-sign pillars (12)."),
        (11, "Practice + CHECK board", "6 latching switches under the big dots, and the CHECK "
             "switch. Sits on the floor."),
        (12, "Number-sign pillars", "Part of the bottom case. They come up through the digits "
             "board and the top plate; the signs are printed on top."),
        (13, "Splice bars", "Only when the case prints in two halves: they join the halves "
             "from the inside."),
    ]
    legend_column(fig, 0.685, 0.93, items, fs=12.5, wrap=54)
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
        tris_e, cols_e, _ = scene(9.0)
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
