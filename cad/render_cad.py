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
       "tile": (0.90, 0.62, 0.30), "cap": (0.20, 0.45, 0.72), "check": (0.25, 0.65, 0.40),
       "cover": (0.80, 0.80, 0.80), "pcb": (0.20, 0.50, 0.25), "battery": (0.55, 0.58, 0.65),
       "speaker": (0.25, 0.25, 0.28), "switch": (0.35, 0.35, 0.38)}


def load_stl(name):
    with open(os.path.join(STL, name + ".stl"), "rb") as f:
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


def scene(explode=0.0):
    lay = json.load(open(os.path.join(OUT, "assembly.json")))
    cache, tris, cols = {}, [], []
    lift = {"shell": 0, "cover": 1.2, "pcb": 0.6, "switch": 0.6, "plate": 2.2, "key": 3.2,
            "tile": 3.0, "cap": 3.2, "check": 3.2, "battery": 0.3, "speaker": 0.9}
    for inst in lay["instances"]:
        if inst["stl"] not in cache:
            cache[inst["stl"]] = load_stl(inst["stl"])
        t = cache[inst["stl"]].copy()
        if "flip_z" in inst:              # plates are stored face-down for printing
            t[..., 1] *= -1               # undo the 180-degree turn about x (a rotation,
            t[..., 2] = inst["flip_z"] - t[..., 2]   # so the winding stays outward)
        t = t + np.array(inst["t"])
        t[..., 2] += explode * lift[inst["cat"]]
        tris.append(t)
        cols.append(np.tile(COL[inst["cat"]], (len(t), 1)))
    for (x0, y0, x1, y1, top) in lay["pcbs"]:
        t = box_tris(x0, y0, top - lay["pcb_t"], x1, y1, top)
        t[..., 2] += explode * lift["pcb"]
        tris.append(t)
        cols.append(np.tile(COL["pcb"], (len(t), 1)))
    bx, by, bl, bw, bt, bz = lay["battery"]
    t = box_tris(bx, by, bz, bx + bl, by + bw, bz + bt)
    t[..., 2] += explode * lift["battery"]
    tris.append(t)
    cols.append(np.tile(COL["battery"], (len(t), 1)))
    sx, sy, sd, st, sz = lay["speaker"]
    t = cyl_tris(sx, sy, sd / 2, sz, sz + st)
    t[..., 2] += explode * lift["speaker"]
    tris.append(t)
    cols.append(np.tile(COL["speaker"], (len(t), 1)))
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
    fig.text(0.015, 0.94, "Shell -> battery + speaker -> PCBs with switches (green, bought) -> "
             "battery cover -> top plate -> keys, number-sign tiles, practice caps, CHECK",
             fontsize=15, color="#444", va="top")
    fig.savefig(os.path.join(PRE, "cad_exploded.png"), facecolor="white")
    plt.close(fig)
    print(f"exploded view {time.time() - t0:.0f}s")


def fig_sections():
    secs = json.load(open(os.path.join(OUT, "sections.json")))
    order = ["plate", "shell", "key", "tile", "cap", "pcb", "switch", "battery", "speaker", "cover"]
    fig = plt.figure(figsize=(20, 15), dpi=100)
    fig.text(0.015, 0.985, "Sparsh CAD: cross-sections (real geometry, cut from the STEP model)",
             fontsize=22, fontweight="bold", va="top")
    panels = [("letters_row_y98", "Through the a-d keys (y = 98 mm), looking from the front",
               (0, 75), (-1, 16), [0.03, 0.66, 0.94, 0.27]),
              ("column_x33", "Through the b, l and v keys (x = 33 mm), looking from the right",
               (0, 161), (-1, 16), [0.03, 0.37, 0.94, 0.25]),
              ("practice_x213", "Through the practice cell's left column (x = 213 mm)",
               (40, 110), (-1, 16), [0.03, 0.05, 0.94, 0.28])]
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
    fig.legend(handles, order, loc="upper right", ncol=10, fontsize=12, frameon=False,
               bbox_to_anchor=(0.99, 0.975))
    fig.savefig(os.path.join(PRE, "cad_sections.png"), facecolor="white")
    plt.close(fig)
    print("sections done")


def fig_parts():
    info = json.load(open(os.path.join(OUT, "parts.json")))
    show = ["top_plate_left", "top_plate_right", "shell_left", "shell_right", "key_b", "key_q",
            "number_sign_tile", "practice_cap", "check_cap", "battery_cover", "splice_bar",
            "slide_knob"]
    show = [s for s in show if s in info]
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


def main():
    tris, cols, _ = scene(0.0)
    print(f"{len(tris)} triangles")
    fig_assembled(tris, cols)
    tris_e, cols_e, _ = scene(9.0)
    fig_exploded(tris_e, cols_e)
    fig_sections()
    fig_parts()


if __name__ == "__main__":
    main()
