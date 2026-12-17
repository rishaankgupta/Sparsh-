"""
Small numpy renderer for the Sparsh concept "photos".

Key bodies and the board are ray-marched signed distance fields (SDFs).
The Braille dots are spherical caps found with exact ray-sphere tests, so all
36 keys can reuse one body render and only the dots are recomputed per key.

Units: millimetres. Axes: x right, y away from the viewer, z up.
These are concept renders, not CAD.
"""
import numpy as np

# ------------------------------------------------------------ key geometry (mm)
KEY_HX, KEY_HY = 6.0, 7.0      # half width / half height of the key top (12 x 14)
KEY_R = 1.8                    # corner radius
CHAMFER = 2.5                  # cut corner at the dot-1 corner (keying + touch cue)
KEY_H = 5.5                    # flange bottom to top face
TOP_T = 1.6                    # top face thickness
SKIRT_T = 1.2                  # skirt wall thickness
FLANGE_W, FLANGE_T = 1.4, 1.0  # flange overhang and thickness
POST_R = 2.4                   # socket post outer radius
SOCKET_R, SOCKET_D = 1.6, 2.0  # socket hole radius and depth (placeholder)
EDGE_R = 0.35                  # rounded top edges
DOT_A, DOT_H = 0.75, 0.7       # dome base radius and height
DOT_S = 2.4                    # dot spacing inside a cell
DOT_R = (DOT_A ** 2 + DOT_H ** 2) / (2 * DOT_H)   # sphere radius of a dome
LATCH = 1.5                    # ASSUMED latch drop of the switch
CLEAR = 0.2                    # gap between the key and the plate hole
NS_DX = -9.2                   # number-sign cell centre, relative to the key centre

# board sample used for the digit "slot" photos
SLOT_TOP = 8.0
SLOT_X0, SLOT_X1, SLOT_HY = -18.5, 11.0, 11.0
SLOT_KEY_Z = SLOT_TOP + LATCH - KEY_H   # key bottom height when the key is up (OFF)


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def lin(srgb):
    return np.asarray(srgb, float) ** 2.2


def dot_offsets(dots, spacing=DOT_S):
    """(x, y) of each dot relative to the cell centre. Dots 1-3 left, 4-6 right."""
    out = []
    for ch in str(dots):
        n = int(ch)
        col, row = (0 if n <= 3 else 1), (n - 1) % 3
        out.append(((col - 0.5) * spacing, (1 - row) * spacing))
    return out


# ------------------------------------------------------------------ SDF parts
def sd_rrect(x, y, hx, hy, r):
    qx = np.abs(x) - hx + r
    qy = np.abs(y) - hy + r
    return (np.hypot(np.maximum(qx, 0), np.maximum(qy, 0))
            + np.minimum(np.maximum(qx, qy), 0) - r)


def sd_key2d(x, y):
    d = sd_rrect(x, y, KEY_HX, KEY_HY, KEY_R)
    # half-plane that cuts the dot-1 corner (x < 0, y > 0)
    dc = (-(x + KEY_HX) + (y - (KEY_HY - CHAMFER))) / np.sqrt(2.0)
    return np.maximum(d, dc)


def sd_extrude(d2, z, z0, z1, re=0.0):
    zc, h = 0.5 * (z0 + z1), 0.5 * (z1 - z0)
    wx = d2 + re
    wy = np.abs(z - zc) - h + re
    return (np.minimum(np.maximum(wx, wy), 0)
            + np.hypot(np.maximum(wx, 0), np.maximum(wy, 0)) - re)


def sd_key(x, y, z):
    k2 = sd_key2d(x, y)
    d = np.minimum(sd_extrude(k2, z, 0.0, KEY_H, EDGE_R),
                   sd_extrude(k2 - FLANGE_W, z, 0.0, FLANGE_T, 0.25))
    d = np.maximum(d, -sd_extrude(k2 + SKIRT_T, z, -1.0, KEY_H - TOP_T))
    rr = np.hypot(x, y)
    d = np.minimum(d, sd_extrude(rr - POST_R, z, 0.0, KEY_H - TOP_T + 0.3))
    d = np.maximum(d, -sd_extrude(rr - SOCKET_R, z, -1.0, SOCKET_D))
    return d


def sd_block(x, y, z):
    cx, hx = 0.5 * (SLOT_X0 + SLOT_X1), 0.5 * (SLOT_X1 - SLOT_X0)
    blk = sd_extrude(sd_rrect(x - cx, y, hx, SLOT_HY, 2.0), z, 0.0, SLOT_TOP, 0.5)
    hole = sd_extrude(sd_key2d(x, y) - CLEAR, z, -1.0, SLOT_TOP + 1.0)
    return np.maximum(blk, -hole)


def sd_slot(x, y, z):
    return np.minimum(sd_block(x, y, z), sd_key(x, y, z - SLOT_KEY_Z))


# ------------------------------------------------------------------- scenes
KEY_ALB = lin((0.70, 0.78, 0.87))     # light blue-grey PLA
BOARD_ALB = lin((0.93, 0.90, 0.84))   # warm off-white PLA
TABLE_ALB = lin((0.74, 0.72, 0.69))


def _key_material(p):
    return np.broadcast_to(KEY_ALB, p.shape).copy()


def _slot_material(p):
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    is_key = sd_key(x, y, z - SLOT_KEY_Z) < sd_block(x, y, z)
    return np.where(is_key[:, None], KEY_ALB[None, :], BOARD_ALB[None, :])


SCENES = {
    "key": dict(sdf=sd_key, material=_key_material, ground=True,
                bmin=np.array([-7.6, -8.6, -0.01]), bmax=np.array([7.6, 8.6, KEY_H + 0.01])),
    "under": dict(sdf=sd_key, material=_key_material, ground=False,
                  bmin=np.array([-7.6, -8.6, -0.01]), bmax=np.array([7.6, 8.6, KEY_H + 0.01])),
    "slot": dict(sdf=sd_slot, material=_slot_material, ground=True,
                 bmin=np.array([SLOT_X0 - 0.1, -SLOT_HY - 0.1, -0.01]),
                 bmax=np.array([SLOT_X1 + 0.1, SLOT_HY + 0.1, SLOT_TOP + LATCH + 0.01])),
}


def key_domes(dots, z_top=KEY_H, cx=0.0, cy=0.0, alb=KEY_ALB):
    return [(cx + dx, cy + dy, z_top, alb) for dx, dy in dot_offsets(dots)]


# ------------------------------------------------------------------- camera
class Camera:
    def __init__(self, target, az, el, dist, view_w, width, height):
        a, e = np.radians(az), np.radians(el)
        self.target = np.asarray(target, float)
        self.pos = self.target + dist * np.array([np.sin(a) * np.cos(e),
                                                  -np.cos(a) * np.cos(e), np.sin(e)])
        f = unit(self.target - self.pos)
        r = unit(np.cross(f, [0.0, 0.0, 1.0]))
        u = np.cross(r, f)
        self.f, self.r, self.u = f, r, u
        self.hw = 0.5 * view_w / dist
        self.hh = self.hw * height / width
        self.W, self.H = width, height
        xs = (np.arange(width) + 0.5) / width * 2 - 1
        ys = 1 - (np.arange(height) + 0.5) / height * 2
        X, Y = np.meshgrid(xs, ys)
        d = f + (X[..., None] * self.hw) * r + (Y[..., None] * self.hh) * u
        d /= np.linalg.norm(d, axis=-1, keepdims=True)
        self.dirs = d.reshape(-1, 3)

    def project(self, pts, ss=1):
        """World points -> pixel (col, row) of the final (downsampled by ss) image."""
        v = np.atleast_2d(pts) - self.pos
        zc = v @ self.f
        sx = (v @ self.r) / zc / self.hw
        sy = (v @ self.u) / zc / self.hh
        col = (sx + 1) / 2 * self.W / ss
        row = (1 - sy) / 2 * self.H / ss
        return np.stack([col, row], axis=1)


# ---------------------------------------------------------- ray utilities
def ray_box(o, d, bmin, bmax):
    dd = np.where(np.abs(d) < 1e-12, 1e-12, d)
    t0 = (bmin - o) / dd
    t1 = (bmax - o) / dd
    tmin = np.max(np.minimum(t0, t1), axis=-1)
    tmax = np.min(np.maximum(t0, t1), axis=-1)
    return np.maximum(tmin, 0.0), tmax


def march(sdf, o, d, t0, t1, eps=3e-3, steps=220):
    t = t0.copy()
    hit = np.zeros(d.shape[0], bool)
    act = np.nonzero(t0 < t1)[0]
    for _ in range(steps):
        if act.size == 0:
            break
        p = o + t[act, None] * d[act]
        h = sdf(p[:, 0], p[:, 1], p[:, 2])
        got = h < eps
        hit[act[got]] = True
        t[act] += np.where(got, 0.0, h)
        gone = t[act] > t1[act]
        act = act[~(got | gone)]
    hit[act] = True          # unresolved after the step limit: treat as a hit
    return np.where(hit, t, np.inf), hit


def normals(sdf, p, e=1e-3):
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    n = np.stack([sdf(x + e, y, z) - sdf(x - e, y, z),
                  sdf(x, y + e, z) - sdf(x, y - e, z),
                  sdf(x, y, z + e) - sdf(x, y, z - e)], axis=1)
    return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)


def soft_shadow(scene, p, L, k=10.0, steps=64):
    res = np.ones(p.shape[0])
    if p.shape[0] == 0:
        return res
    Lb = np.broadcast_to(L, p.shape)
    tin, tout = ray_box(p, Lb, scene["bmin"], scene["bmax"])
    t = np.maximum(tin, 0.02)
    act = np.nonzero(tin < tout)[0]
    sdf = scene["sdf"]
    for _ in range(steps):
        if act.size == 0:
            break
        q = p[act] + t[act, None] * L
        h = sdf(q[:, 0], q[:, 1], q[:, 2])
        res[act] = np.minimum(res[act], k * h / t[act])
        t[act] += np.clip(h, 0.02, 0.8)
        done = (h < 1e-3) | (t[act] > tout[act])
        act = act[~done]
    r = np.clip(res, 0, 1)
    return r * r * (3 - 2 * r)


def ambient_occ(scene, p, n, samples=5, step=0.3):
    sdf = scene["sdf"]
    occ = np.zeros(p.shape[0])
    w = 1.0
    for i in range(1, samples + 1):
        h = step * i
        q = p + n * h
        d = sdf(q[:, 0], q[:, 1], q[:, 2])
        if scene["ground"]:
            d = np.minimum(d, q[:, 2])
        occ += w * np.maximum(h - d, 0)
        w *= 0.65
    return np.clip(1 - 1.2 * occ / step, 0.15, 1.0)


# ----------------------------------------------------------------- lighting
def make_light(az=-55, el=42, below=False):
    s = -1 if below else 1
    a, e = np.radians(az), np.radians(el)
    L = unit([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), s * np.sin(e)])
    F = unit([0.8, -0.6, s * 0.45])
    return dict(L=L, F=F, key=1.05, fill=0.28, amb=0.42, spec=0.10, shine=36.0, k=10.0)


# ------------------------------------------------------------- base render
def render_base(scene_name, cam, light, chunk=250_000):
    sc = SCENES[scene_name]
    N = cam.dirs.shape[0]
    o = cam.pos
    out = dict(kind=np.zeros(N, np.int8), t=np.full(N, np.inf),
               P=np.zeros((N, 3), np.float32), N=np.zeros((N, 3), np.float32),
               sh=np.ones(N, np.float32), ao=np.ones(N, np.float32),
               alb=np.zeros((N, 3), np.float32))
    for s in range(0, N, chunk):
        d = cam.dirs[s:s + chunk]
        tin, tout = ray_box(o[None, :], d, sc["bmin"], sc["bmax"])
        t, hit = march(sc["sdf"], o, d, tin, tout)
        kind = np.where(hit, 2, 0).astype(np.int8)
        if sc["ground"]:
            tg = np.where(d[:, 2] < -1e-9, -o[2] / np.where(d[:, 2] == 0, -1, d[:, 2]), np.inf)
            g = (~hit) & np.isfinite(tg)
            t = np.where(g, tg, t)
            kind = np.where(g, 1, kind).astype(np.int8)
        idx = np.nonzero(kind > 0)[0]
        p = o + t[idx, None] * d[idx]
        n = np.zeros_like(p)
        k2 = kind[idx] == 2
        n[k2] = normals(sc["sdf"], p[k2])
        n[~k2] = [0.0, 0.0, 1.0]
        alb = np.zeros_like(p)
        alb[k2] = sc["material"](p[k2])
        alb[~k2] = TABLE_ALB
        sh = soft_shadow(sc, p + n * 0.01, light["L"], k=light["k"])
        ao = ambient_occ(sc, p + n * 0.002, n)
        sl = slice(s, s + d.shape[0])
        out["kind"][sl] = kind
        out["t"][sl] = t
        gi = idx + s
        out["P"][gi] = p
        out["N"][gi] = n
        out["alb"][gi] = alb
        out["sh"][gi] = sh
        out["ao"][gi] = ao
    return out


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------- dots + final shade
def shade(base, cam, scene_name, domes, light, ss=2, bg_top=(0.93, 0.93, 0.95),
          bg_bot=(0.80, 0.80, 0.83)):
    sc = SCENES[scene_name]
    N = cam.dirs.shape[0]
    D, o = cam.dirs, cam.pos
    kind = base["kind"].copy()
    t = base["t"].copy()
    P = base["P"].astype(np.float64)
    Nr = base["N"].astype(np.float64)
    sh = base["sh"].astype(np.float64)
    ao = base["ao"].astype(np.float64)
    alb = base["alb"].astype(np.float64)
    dome_id = np.full(N, -1)

    cen = np.array([[x, y, zt + DOT_H - DOT_R] for (x, y, zt, _) in domes]) if domes else np.zeros((0, 3))
    ztop = np.array([zt for (_, _, zt, _) in domes]) if domes else np.zeros(0)

    # exact ray / spherical-cap hits
    for i, c in enumerate(cen):
        oc = o - c
        b = D @ oc
        disc = b * b - (oc @ oc - DOT_R * DOT_R)
        ok = disc > 0
        tt = np.full(N, np.inf)
        tt[ok] = -b[ok] - np.sqrt(disc[ok])
        z = o[2] + tt * D[:, 2]
        v = ok & (tt > 0) & (z >= ztop[i] - 1e-4) & (tt < t)
        t[v] = tt[v]
        dome_id[v] = i

    idx = np.nonzero(dome_id >= 0)[0]
    if idx.size:
        Pd = o + t[idx, None] * D[idx]
        Nd = (Pd - cen[dome_id[idx]]) / DOT_R
        P[idx], Nr[idx], kind[idx] = Pd, Nd, 3
        alb[idx] = np.array([domes[k][3] for k in dome_id[idx]])
        ao[idx] = 0.6 + 0.4 * smoothstep(0, 1, (Pd[:, 2] - ztop[dome_id[idx]]) / DOT_H)
        sh[idx] = soft_shadow(sc, Pd + Nd * 0.01, light["L"], k=light["k"])

    # shadows and contact darkening from the dots onto everything else
    L = light["L"]
    act = np.nonzero(kind > 0)[0]
    Pa, Na = P[act], Nr[act]
    sh_a, ao_a, id_a = sh[act], ao[act], dome_id[act]
    for i, c in enumerate(cen):
        v = c - Pa
        bl = v @ L
        d2 = (v * v).sum(1)
        perp = np.sqrt(np.maximum(d2 - bl * bl, 0)) - DOT_R
        s = np.clip(light["k"] * perp / np.maximum(bl, 1e-6), 0, 1)
        s = np.where((bl > 0) & (id_a != i), s * s * (3 - 2 * s), 1.0)
        sh_a = np.minimum(sh_a, s)
        ce = np.array([c[0], c[1], ztop[i] + 0.28])
        w = ce - Pa
        dd = np.sqrt((w * w).sum(1)) + 1e-6
        occ = np.clip((Na * w).sum(1) / dd, 0, 1) * (0.62 / dd) ** 2
        ao_a *= 1 - 0.85 * np.clip(np.where(id_a == i, 0, occ), 0, 1)
    sh[act], ao[act] = sh_a, ao_a

    # lighting
    ndl = np.clip((Nr * L).sum(1), 0, None)
    ndf = np.clip((Nr * light["F"]).sum(1), 0, None)
    sky = 0.55 + 0.45 * Nr[:, 2] * (1 if sc["ground"] else -1)
    Hh = L[None, :] - D
    Hh /= np.linalg.norm(Hh, axis=1, keepdims=True)
    spec = np.clip((Nr * Hh).sum(1), 0, None) ** light["shine"]
    col = alb * (light["amb"] * (ao * sky)[:, None]
                 + light["key"] * (ndl * sh)[:, None]
                 + light["fill"] * (ndf * ao)[:, None])
    col += light["spec"] * (spec * sh * (kind > 1))[:, None]

    # background (rays that hit nothing)
    rows = np.repeat(np.linspace(0, 1, cam.H), cam.W)
    bg = lin(bg_top)[None, :] * (1 - rows[:, None]) + lin(bg_bot)[None, :] * rows[:, None]
    col = np.where((kind == 0)[:, None], bg, col)

    img = col.reshape(cam.H, cam.W, 3)
    if ss > 1:
        img = img.reshape(cam.H // ss, ss, cam.W // ss, ss, 3).mean(axis=(1, 3))
    # soft vignette
    h, w = img.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    r2 = ((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2
    img *= (1 - 0.10 * np.clip(r2 - 0.3, 0, None))[..., None]
    return np.clip(img, 0, 1) ** (1 / 2.2)
