"""Round death splashes with lots of variety, same brush style (one flat colour, soft rounded
shapes). Every variant is rolled from one of 5 splash types with random core, strokes, drops,
drop trails, satellite blobs, a random lean and random size, so no two look alike.
Animation (24 fps, 14 frames): bright pop in the middle with overshoot, strokes shoot out and
settle, drops fly out as teardrops and land with a squash, a small bounce at the end."""
import os
import sys
import zlib
import numpy as np
from PIL import Image, ImageFilter

OUT = '/home/claude/squished_assets/marks'
os.makedirs(OUT, exist_ok=True)
SS = 3
ALPHA = 0.90
NF = 14
VARIANTS = int(os.environ.get('VARIANTS', '8'))
UNITS = {
    'cherry':      ((212, 58, 84), 250),
    'grape':       ((138, 90, 188), 250),
    'malina':      ((228, 86, 136), 250),
    'malina_mini': ((228, 86, 136), 185),
    'tomato':      ((236, 92, 56), 270),
    'potato':      ((240, 212, 132), 285),
    'avocado':     ((136, 188, 70), 285),
    'avocado_pit': ((126, 80, 48), 165),
    'ant_small':   ((74, 68, 80), 215),
    'ant_fast':    ((74, 68, 80), 230),
    'ant_strong':  ((74, 68, 80), 300),
    'ant_queen':   ((74, 68, 80), 320),
}
TYPES = ['classic', 'burst', 'blob', 'lean', 'double']
FINGER_MIX = {          # bump (fat, short), streak (thin with a round end), taper (pointed)
    'classic': (0.60, 0.25, 0.15), 'burst': (0.20, 0.55, 0.25), 'blob': (0.80, 0.20, 0.00),
    'lean': (0.30, 0.40, 0.30), 'double': (0.50, 0.30, 0.20)}
N_FINGERS = {'classic': (7, 11), 'burst': (10, 15), 'blob': (3, 6), 'lean': (6, 10), 'double': (8, 12)}
LEAN = {'classic': (0.0, 0.25), 'burst': (0.0, 0.2), 'blob': (0.0, 0.2), 'lean': (0.45, 0.7), 'double': (0.1, 0.3)}


def design(seed, S0, kind=None):
    rng = np.random.default_rng(seed)
    kind = kind or TYPES[int(rng.integers(len(TYPES)))]
    S = S0 * rng.uniform(0.86, 1.12)
    phi = rng.uniform(0, 2 * np.pi)                       # lean direction
    beta = rng.uniform(*LEAN[kind])
    lean = lambda a: 1 + beta * np.cos(a - phi)
    ux, uy = np.cos(phi), np.sin(phi)
    core = []                                             # (x, y, r)
    if kind in ('classic', 'burst'):
        core.append((0.0, 0.0, S * rng.uniform(0.25, 0.31)))
        for _ in range(int(rng.integers(1, 3))):
            a = rng.uniform(0, 2 * np.pi); d = S * rng.uniform(0.07, 0.14)
            core.append((d * np.cos(a), d * np.sin(a), S * rng.uniform(0.15, 0.22)))
    elif kind == 'blob':
        for _ in range(int(rng.integers(3, 6))):
            a = rng.uniform(0, 2 * np.pi); d = S * rng.uniform(0.0, 0.17)
            core.append((d * np.cos(a), d * np.sin(a), S * rng.uniform(0.18, 0.28)))
    elif kind == 'lean':
        for j, f in enumerate((-0.10, 0.03, 0.16)):
            core.append((ux * f * S, uy * f * S, S * (0.27 - 0.04 * j) * rng.uniform(0.9, 1.08)))
    else:  # double
        a = rng.uniform(0, np.pi); d = S * rng.uniform(0.15, 0.20)
        for sgn in (-1, 1):
            core.append((sgn * d * np.cos(a), sgn * d * np.sin(a), S * rng.uniform(0.20, 0.25)))
    rcore = max(np.hypot(x, y) + r for x, y, r in core)
    fingers = []
    n = int(rng.integers(N_FINGERS[kind][0], N_FINGERS[kind][1] + 1))
    base = rng.uniform(0, 2 * np.pi)
    for i in range(n):
        if kind == 'lean' and rng.random() < 0.65:
            ang = phi + rng.normal(0, 0.75)
        else:
            ang = base + 2 * np.pi * i / n + rng.uniform(-0.45, 0.45) * (2 * np.pi / n)
        t = rng.choice(3, p=FINGER_MIX[kind])
        L = lean(ang)
        if t == 0:
            f = dict(kind='bump', w=S * rng.uniform(0.14, 0.22), tip=min(0.9 * S, S * rng.uniform(0.34, 0.46) * L))
        elif t == 1:
            f = dict(kind='streak', w=S * rng.uniform(0.065, 0.10), tip=min(0.9 * S, S * rng.uniform(0.44, 0.60) * L),
                     bulb=S * rng.uniform(0.045, 0.075))
        else:
            f = dict(kind='taper', w=S * rng.uniform(0.10, 0.16), tip=min(0.9 * S, S * rng.uniform(0.42, 0.58) * L))
        f['tip'] = max(f['tip'], rcore * 1.05)
        f['ang'] = ang
        f['delay'] = rng.uniform(0.0, 0.12)
        fingers.append(f)
    drops = []
    for _ in range(int(rng.integers(1, 7))):
        a = phi + rng.normal(0, 1.1) if (kind == 'lean' and rng.random() < 0.7) else rng.uniform(0, 2 * np.pi)
        drops.append(dict(ang=a, dist=min(0.88 * S, S * rng.uniform(0.52, 0.74) * lean(a)),
                          r=S * rng.uniform(0.022, 0.065), delay=rng.uniform(0.05, 0.18)))
    if rng.random() < 0.45:                               # a loose trail of shrinking drops
        a = phi + rng.normal(0, 0.5)
        d = S * rng.uniform(0.50, 0.58)
        r = S * rng.uniform(0.045, 0.06)
        for j in range(int(rng.integers(2, 4))):
            drops.append(dict(ang=a + rng.normal(0, 0.09), dist=min(0.9 * S, d), r=r, delay=0.06 + 0.035 * j))
            d += S * rng.uniform(0.08, 0.14)
            r *= rng.uniform(0.6, 0.85)
    sats = []
    for _ in range(int(rng.choice([0, 0, 1, 1, 2]))):     # medium satellite blobs
        a = rng.uniform(0, 2 * np.pi)
        sats.append(dict(ang=a, dist=S * rng.uniform(0.42, 0.55), r=S * rng.uniform(0.07, 0.11),
                         neck=bool(rng.random() < 0.6), delay=rng.uniform(0.04, 0.12)))
    return dict(kind=kind, S=S, core=core, rcore=rcore, fingers=fingers, drops=drops, sats=sats)


def ease_out_back(t, s=1.8):
    t = np.clip(t, 0, 1)
    return 1 + (s + 1) * (t - 1) ** 3 + s * (t - 1) ** 2


def ease_out(t):
    t = np.clip(t, 0, 1)
    return 1 - (1 - t) ** 3


def shapes_at(D, tau):
    final = tau is None
    t = 1.0 if final else tau
    out = []                                              # ('disc', x, y, r) / ('cap', x0, y0, x1, y1, r)
    c = 1.0 if final else float(np.interp(t, [0, 0.06, 0.14, 0.22, 0.32, 1.0], [0.30, 0.85, 1.14, 0.96, 1.0, 1.0]))
    for x, y, r in D['core']:
        out.append(('disc', x * c, y * c, r * c))
    for f in D['fingers']:
        g = 1.0 if final else ease_out_back((t - 0.04 - f['delay']) / 0.30)
        if g <= 0:
            continue
        ux, uy = np.cos(f['ang']), np.sin(f['ang'])
        if f['kind'] == 'bump':
            r = f['w'] / 2
            L = max(0.0, (f['tip'] - r) * g)
            out.append(('cap', 0, 0, ux * L, uy * L, r * min(1.0, 0.55 + 0.45 * g)))
        elif f['kind'] == 'streak':
            # neck thick at the splash, thinner toward the round end
            rb = f['bulb']
            L = max(0.0, (f['tip'] - rb) * g)
            for j in range(10):
                q = j / 9
                out.append(('disc', ux * L * q, uy * L * q, (f['w'] / 2) * (1.7 - 0.8 * q)))
            out.append(('disc', ux * L, uy * L, rb * min(1.0, 0.4 + 0.6 * g)))
        else:  # taper: overlapping discs shrinking toward the point
            L = f['tip'] * g
            for j in range(9):
                q = j / 8
                out.append(('disc', ux * L * q, uy * L * q, (f['w'] / 2) * (1 - 0.82 * q)))
    for s_ in D['sats']:
        g = 1.0 if final else ease_out((t - 0.06 - s_['delay']) / 0.30)
        if g <= 0:
            continue
        ux, uy = np.cos(s_['ang']), np.sin(s_['ang'])
        d = s_['dist'] * g
        out.append(('disc', ux * d, uy * d, s_['r'] * (0.6 + 0.4 * g)))
        if s_['neck']:
            out.append(('cap', 0, 0, ux * d, uy * d, s_['r'] * 0.35))
    for dr in D['drops']:
        if final:
            p, flying, squash = 1.0, False, 1.0
        else:
            u = (t - 0.08 - dr['delay']) / 0.28
            if u <= 0:
                continue
            p = ease_out(u)
            flying = u < 1
            landed = (t - 0.08 - dr['delay'] - 0.28) / 0.12
            squash = 1.0 if flying else float(np.interp(landed, [0, 0.5, 1], [1.25, 0.92, 1.0]))
        ux, uy = np.cos(dr['ang']), np.sin(dr['ang'])
        start = D['rcore'] * 0.7
        dist = start + (dr['dist'] - start) * p
        x, y = ux * dist, uy * dist
        if flying:
            tail = min(dist - start, 2.2 * dr['r'])
            for j in range(7):
                q = j / 6
                out.append(('disc', x - ux * tail * q, y - uy * tail * q, dr['r'] * (0.95 - 0.62 * q)))
        else:
            out.append(('disc', x, y, dr['r'] * squash))
    bounce = 1.0 if final else float(np.interp(t, [0, 0.38, 0.50, 0.62, 0.74, 1.0], [1.0, 1.0, 1.035, 0.985, 1.0, 1.0]))
    flash = 0.0 if final else float(np.interp(t, [0, 0.10, 0.30, 1.0], [0.45, 0.35, 0.0, 0.0]))
    return out, bounce, flash


def extent(D):
    shapes, _, _ = shapes_at(D, None)
    e = 0.0
    for sh in shapes:
        if sh[0] == 'disc':
            e = max(e, np.hypot(sh[1], sh[2]) + sh[3])
        else:
            e = max(e, np.hypot(sh[3], sh[4]) + sh[5], np.hypot(sh[1], sh[2]) + sh[5])
    return e


def rasterize(shapes, bounce, W, H):
    Hs, Ws = H * SS, W * SS
    cx, cy = Ws / 2.0, Hs / 2.0
    a = np.zeros((Hs, Ws), np.float32)
    for sh in shapes:
        if sh[0] == 'disc':
            x0 = x1 = sh[1]; y0 = y1 = sh[2]; r = sh[3]
        else:
            x0, y0, x1, y1, r = sh[1:]
        X0, Y0 = cx + x0 * bounce * SS, cy + y0 * bounce * SS
        X1, Y1 = cx + x1 * bounce * SS, cy + y1 * bounce * SS
        R = r * bounce * SS
        if R <= 0.2:
            continue
        bx0 = max(0, int(np.floor(min(X0, X1) - R - 2))); bx1 = min(Ws, int(np.ceil(max(X0, X1) + R + 2)))
        by0 = max(0, int(np.floor(min(Y0, Y1) - R - 2))); by1 = min(Hs, int(np.ceil(max(Y0, Y1) + R + 2)))
        if bx1 <= bx0 or by1 <= by0:
            continue
        yy, xx = np.mgrid[by0:by1, bx0:bx1].astype(np.float32)
        dx, dy = X1 - X0, Y1 - Y0
        L2 = dx * dx + dy * dy
        if L2 < 1e-9:
            d = np.hypot(xx - X0, yy - Y0)
        else:
            s = np.clip(((xx - X0) * dx + (yy - Y0) * dy) / L2, 0, 1)
            d = np.hypot(xx - (X0 + s * dx), yy - (Y0 + s * dy))
        a[by0:by1, bx0:bx1] = np.maximum(a[by0:by1, bx0:bx1], np.clip(R - d + 0.5, 0, 1))
    img = Image.fromarray((a * 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)
    return np.asarray(img.filter(ImageFilter.GaussianBlur(0.8))).astype(float) / 255.0


def to_rgba(al, color, flash=0.0):
    H, W = al.shape
    c = np.array(color, float) * (1 - flash) + 255.0 * flash
    rgba = np.zeros((H, W, 4), np.uint8)
    rgba[..., :3] = np.clip(c, 0, 255).astype(np.uint8)
    rgba[..., 3] = (np.clip(al, 0, 1) * ALPHA * 255).astype(np.uint8)
    return Image.fromarray(rgba, 'RGBA')


def make_unit(name, variants=VARIANTS):
    color, S = UNITS[name]
    seed0 = zlib.crc32(name.encode()) % 100000
    kinds = []
    for v in range(variants):
        kind = TYPES[v % len(TYPES)] if v < len(TYPES) else None   # every type at least once
        D = design(seed0 * 31 + 977 * v + 13, S, kind)
        kinds.append(D['kind'])
        size = int(np.ceil(2 * extent(D) * 1.06)) + 14
        W = H = size
        shapes, b, fl = shapes_at(D, None)
        to_rgba(rasterize(shapes, b, W, H), color).save(f'{OUT}/{name}_splash_{v}.png')
        strip = Image.new('RGBA', (W * NF, H), (0, 0, 0, 0))
        for f in range(NF):
            shapes, b, fl = shapes_at(D, (f + 1) / NF)
            strip.paste(to_rgba(rasterize(shapes, b, W, H), color, fl), (f * W, 0))
        strip.save(f'{OUT}/{name}_splash_{v}_anim.png')
    print(name, variants, 'variants:', kinds)


if __name__ == '__main__':
    for n in (sys.argv[1:] or list(UNITS)):
        make_unit(n)
