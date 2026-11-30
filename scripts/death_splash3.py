"""Aesthetic round death splashes: smooth, chunky, gooey liquid shapes in the flat brush style.
Shapes are built from signed-distance primitives (discs and smooth tapered strokes) joined
with a smooth union, so lobes melt into the middle with round inner corners (no beads, no
sharp joins). Variety per variant: lumpy core, 5-9 lobes of different lengths, 0-2 long arms
with a round end, 2-5 drops, an optional satellite blob joined by a liquid bridge, a lean.
Animation (24 fps, 14 frames): bright pop with overshoot, lobes and arms shoot out and settle,
drops fly out as teardrops and land with a squash, a small bounce at the end."""
import os
import sys
import zlib
import numpy as np
from PIL import Image, ImageFilter

OUT = '/home/claude/squished_assets/marks'
os.makedirs(OUT, exist_ok=True)
SS = 3
ALPHA = 0.90
SHADE = float(os.environ.get('SHADE', '0'))
CEL = os.environ.get('CEL', '0') == '1'   # how much lighter the middle pool is (0 = flat)
NF = 14
VARIANTS = int(os.environ.get('VARIANTS', '8'))
UNITS = {
    'cherry':      ((212, 58, 84), 250),
    'grape':       ((138, 90, 188), 250),
    'malina':      ((228, 86, 136), 250),
    'malina_mini': ((228, 86, 136), 185),
    'tomato':      ((236, 92, 56), 270),
    'potato':      ((242, 202, 98), 285),
    'avocado':     ((136, 188, 70), 285),
    'avocado_pit': ((126, 80, 48), 165),
    'ant_small':   ((74, 68, 80), 215),
    'ant_fast':    ((74, 68, 80), 230),      # (strong ant and queen dropped, Nov 2026)
    'mouse':       ((118, 108, 114), 360),
    'butterfly':   ((138, 134, 128), 230),
    # the enemies approved Nov 29 (sizes ~0.7 x the art's width, so the splash is ~1.25x the enemy on screen)
    'ladybug':     ((205, 52, 44), 242),
    'firebug':     ((188, 72, 40), 272),
    'hedgehog':    ((128, 92, 64), 142),
    'squirrel':    ((176, 108, 62), 158),
    'wasp':        ((228, 186, 50), 145),
    # Nov 30: every enemy is an ant now (the Nov 29 animals above are dropped): the mixed ants and the 6 boss ants
    'fire_ant':         ((200, 64, 36), 210),
    'wasp_ant':         ((228, 186, 50), 230),
    'butterfly_ant':    ((138, 134, 128), 200),
    'boss_brute':       ((60, 56, 64), 260),
    'boss_warrior':     ((70, 64, 70), 240),
    'boss_mandible':    ((110, 36, 44), 240),
    'boss_king':        ((150, 30, 44), 240),
    'boss_quad':        ((64, 58, 70), 200),
    'boss_radioactive': ((110, 210, 70), 280),
}


# ---------------------------------------------------------------- design
def design(seed, S0):
    rng = np.random.default_rng(seed)
    S = S0 * rng.uniform(0.90, 1.10)
    phi = rng.uniform(0, 2 * np.pi)                    # lean direction
    beta = rng.uniform(0.0, 0.35)
    lean = lambda a: 1 + beta * np.cos(a - phi)
    core = [(0.0, 0.0, S * rng.uniform(0.28, 0.32))]
    if rng.random() < 0.4:                              # a slightly lumpy middle now and then
        a = rng.uniform(0, 2 * np.pi); d = S * rng.uniform(0.05, 0.09)
        core.append((d * np.cos(a), d * np.sin(a), S * rng.uniform(0.20, 0.24)))
    lobes = []
    n_f, n_b = int(rng.integers(5, 8)), int(rng.integers(2, 5))
    kinds = ['f'] * n_f + ['b'] * n_b
    rng.shuffle(kinds)
    n = len(kinds)
    base = rng.uniform(0, 2 * np.pi)
    for i, kind in enumerate(kinds):
        ang = base + 2 * np.pi * i / n + rng.uniform(-0.25, 0.25) * (2 * np.pi / n)
        if kind == 'f':                                  # finger: chunky, sometimes a round tip
            rt = S * rng.uniform(0.06, 0.09)
            lb = dict(ang=ang, r0=rt * rng.uniform(1.2, 1.5), rt=rt,
                      tip=min(S * rng.uniform(0.43, 0.56) * lean(ang), 0.62 * S), delay=rng.uniform(0.0, 0.10))
            if rng.random() < 0.35:
                lb['bulb'] = rt * rng.uniform(1.1, 1.3)
        else:                                            # bump: broad, low wave on the edge
            rt = S * rng.uniform(0.09, 0.12)
            lb = dict(ang=ang, r0=rt * rng.uniform(1.0, 1.15), rt=rt,
                      tip=S * rng.uniform(0.35, 0.41) * lean(ang), delay=rng.uniform(0.0, 0.08))
        lobes.append(lb)
    arms = []
    for _ in range(int(rng.choice([0, 1, 1, 2]))):
        ang = phi + rng.normal(0, 0.9)
        rt = S * rng.uniform(0.038, 0.055)
        arms.append(dict(ang=ang, r0=rt * rng.uniform(2.0, 2.8), rt=rt, bulb=rt * rng.uniform(1.4, 1.8),
                         tip=S * rng.uniform(0.58, 0.72), delay=rng.uniform(0.04, 0.12)))
    drops = []
    for _ in range(int(rng.integers(2, 6))):
        a = phi + rng.normal(0, 0.8) if rng.random() < 0.6 else rng.uniform(0, 2 * np.pi)
        drops.append(dict(ang=a, dist=S * rng.uniform(0.58, 0.80), r=S * rng.uniform(0.03, 0.065),
                          delay=rng.uniform(0.05, 0.16)))
    sats = []
    if rng.random() < 0.45:
        a = rng.uniform(0, 2 * np.pi)
        sats.append(dict(ang=a, dist=S * rng.uniform(0.44, 0.52), r=S * rng.uniform(0.085, 0.12),
                         bridge=bool(rng.random() < 0.6), delay=rng.uniform(0.04, 0.10)))
    return dict(S=S, k=S * rng.uniform(0.035, 0.05), core=core, lobes=lobes, arms=arms, drops=drops, sats=sats)


def ease_out_back(t, s=1.8):
    t = np.clip(t, 0, 1)
    return 1 + (s + 1) * (t - 1) ** 3 + s * (t - 1) ** 2


def ease_out(t):
    t = np.clip(t, 0, 1)
    return 1 - (1 - t) ** 3


def prims_at(D, tau):
    """primitives at time tau (None = final): ('disc', x, y, r) / ('cone', x0, y0, r0, x1, y1, r1);
    each tagged with whether it joins the smooth union ('goo') or stays separate ('drop')"""
    final = tau is None
    t = 1.0 if final else tau
    goo, sep = [], []
    c = 1.0 if final else float(np.interp(t, [0, 0.06, 0.14, 0.22, 0.32, 1.0], [0.30, 0.85, 1.14, 0.96, 1.0, 1.0]))
    for x, y, r in D['core']:
        goo.append(('disc', x * c, y * c, r * c))
    for lb in D['lobes'] + D['arms']:
        g = 1.0 if final else ease_out_back((t - 0.04 - lb['delay']) / 0.30)
        if g <= 0:
            continue
        ux, uy = np.cos(lb['ang']), np.sin(lb['ang'])
        end_r = lb['rt'] * min(1.0, 0.5 + 0.5 * g)
        L = max(0.0, (lb['tip'] - lb.get('bulb', lb['rt'])) * g)
        start = 0.10 * D['S']
        if L > start:
            goo.append(('cone', ux * start, uy * start, lb['r0'], ux * L, uy * L, end_r))
        if 'bulb' in lb:
            goo.append(('disc', ux * L, uy * L, lb['bulb'] * min(1.0, 0.4 + 0.6 * g)))
    for s_ in D['sats']:
        g = 1.0 if final else ease_out((t - 0.06 - s_['delay']) / 0.30)
        if g <= 0:
            continue
        ux, uy = np.cos(s_['ang']), np.sin(s_['ang'])
        d = s_['dist'] * g
        target = goo if s_['bridge'] else sep
        target.append(('disc', ux * d, uy * d, s_['r'] * (0.6 + 0.4 * g)))
        if s_['bridge']:
            goo.append(('cone', ux * 0.15 * D['S'], uy * 0.15 * D['S'], s_['r'] * 0.55, ux * d, uy * d, s_['r'] * 0.38))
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
        start = 0.25 * D['S']
        dist = start + (dr['dist'] - start) * p
        x, y = ux * dist, uy * dist
        if flying:
            tail = min(dist - start, 2.4 * dr['r'])
            sep.append(('cone', x - ux * tail, y - uy * tail, dr['r'] * 0.25, x, y, dr['r'] * 0.95))
        else:
            sep.append(('disc', x, y, dr['r'] * squash))
    bounce = 1.0 if final else float(np.interp(t, [0, 0.38, 0.50, 0.62, 0.74, 1.0], [1.0, 1.0, 1.035, 0.985, 1.0, 1.0]))
    flash = 0.0 if final else float(np.interp(t, [0, 0.10, 0.30, 1.0], [0.45, 0.35, 0.0, 0.0]))
    return goo, sep, bounce, flash


# ---------------------------------------------------------------- signed distances
def sd_disc(xx, yy, x, y, r):
    return np.hypot(xx - x, yy - y) - r


def sd_cone(xx, yy, x0, y0, r0, x1, y1, r1):
    """uneven capsule (round cone) from (x0, y0, r0) to (x1, y1, r1)"""
    dx, dy = x1 - x0, y1 - y0
    h = np.hypot(dx, dy)
    if h <= abs(r0 - r1) + 1e-6:                       # one circle swallows the other
        return np.minimum(sd_disc(xx, yy, x0, y0, r0), sd_disc(xx, yy, x1, y1, r1))
    ux, uy = dx / h, dy / h
    px = (xx - x0) * uy - (yy - y0) * ux               # across
    py = (xx - x0) * ux + (yy - y0) * uy               # along
    px = np.abs(px)
    b = (r0 - r1) / h
    a = np.sqrt(1 - b * b)
    k = -b * px + a * py
    d_mid = a * px + b * py - r0
    d_start = np.hypot(px, py) - r0
    d_end = np.hypot(px, py - h) - r1
    return np.where(k < 0, d_start, np.where(k > a * h, d_end, d_mid))


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def bbox(p):
    if p[0] == 'disc':
        _, x, y, r = p
        return x - r, y - r, x + r, y + r
    _, x0, y0, r0, x1, y1, r1 = p
    R = max(r0, r1)
    return min(x0, x1) - R, min(y0, y1) - R, max(x0, x1) + R, max(y0, y1) + R


def rasterize(goo, sep, bounce, k, W, H):
    Hs, Ws = H * SS, W * SS
    cx, cy = Ws / 2.0, Hs / 2.0
    big = 1e4
    D = np.full((Hs, Ws), big, np.float32)
    kk = k * bounce * SS

    def scaled(p):
        if p[0] == 'disc':
            return ('disc', cx + p[1] * bounce * SS, cy + p[2] * bounce * SS, p[3] * bounce * SS)
        return ('cone', cx + p[1] * bounce * SS, cy + p[2] * bounce * SS, p[3] * bounce * SS,
                cx + p[4] * bounce * SS, cy + p[5] * bounce * SS, p[6] * bounce * SS)

    for group, smooth in ((goo, True), (sep, False)):
        for p in group:
            q = scaled(p)
            if (q[3] if q[0] == 'disc' else max(q[3], q[6])) < 0.3:
                continue
            x0, y0, x1, y1 = bbox(q)
            pad = (kk if smooth else 0) + 3
            bx0, by0 = max(0, int(x0 - pad)), max(0, int(y0 - pad))
            bx1, by1 = min(Ws, int(x1 + pad) + 1), min(Hs, int(y1 + pad) + 1)
            if bx1 <= bx0 or by1 <= by0:
                continue
            yy, xx = np.mgrid[by0:by1, bx0:bx1].astype(np.float32)
            d = sd_disc(xx, yy, *q[1:]) if q[0] == 'disc' else sd_cone(xx, yy, *q[1:])
            win = D[by0:by1, bx0:bx1]
            D[by0:by1, bx0:bx1] = smin(win, d, kk) if smooth else np.minimum(win, d)
    a = np.clip(0.5 - D, 0, 1)
    A = Image.fromarray((a * 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)
    A = np.asarray(A.filter(ImageFilter.GaussianBlur(0.7))).astype(float) / 255.0
    w = np.zeros_like(A)
    core = goo[0] if goo and goo[0][0] == 'disc' else None
    if core is not None and SHADE > 0:
        R = core[3] * bounce
        px = W / 2.0 + core[1] * bounce - 0.16 * R          # light comes from the top left
        py = H / 2.0 + core[2] * bounce - 0.20 * R
        yy, xx = np.mgrid[0:H, 0:W].astype(float)
        if CEL:                                              # two flat tones: a lighter inner pool with a soft edge
            d = np.hypot(xx - px, yy - py) - 0.62 * R
            w = np.clip(0.5 - d / 1.6, 0, 1)
        else:
            t = np.clip((np.hypot(xx - px, yy - py) - 0.10 * R) / (1.05 * R), 0, 1)
            w = 1 - t * t * (3 - 2 * t)                      # 1 in the middle, 0 by the edge of the pool
    return A, w


def extent(D):
    goo, sep, _, _ = prims_at(D, None)
    e = 0.0
    for p in goo + sep:
        x0, y0, x1, y1 = bbox(p)
        e = max(e, abs(x0), abs(y0), abs(x1), abs(y1))
    return e


def to_rgba(field, color, flash=0.0):
    al, w = field
    H, W = al.shape
    c = np.array(color, float)
    col = c[None, None, :] + (255 - c)[None, None, :] * (SHADE * w[..., None])
    col = col * (1 - flash) + 255.0 * flash
    rgba = np.zeros((H, W, 4), np.uint8)
    rgba[..., :3] = np.clip(col, 0, 255).astype(np.uint8)
    rgba[..., 3] = (np.clip(al, 0, 1) * ALPHA * 255).astype(np.uint8)
    return Image.fromarray(rgba, 'RGBA')


def make_unit(name, variants=VARIANTS, anim=True):
    color, S = UNITS[name]
    seed0 = zlib.crc32(name.encode()) % 100000
    for v in range(variants):
        D = design(seed0 * 31 + 977 * v + 13, S)
        size = int(np.ceil(2 * extent(D) * 1.06)) + 14
        W = H = size
        goo, sep, b, fl = prims_at(D, None)
        to_rgba(rasterize(goo, sep, b, D['k'], W, H), color).save(f'{OUT}/{name}_splash_{v}.png')
        if anim:
            strip = Image.new('RGBA', (W * NF, H), (0, 0, 0, 0))
            for f in range(NF):
                goo, sep, b, fl = prims_at(D, (f + 1) / NF)
                strip.paste(to_rgba(rasterize(goo, sep, b, D['k'], W, H), color, fl), (f * W, 0))
            strip.save(f'{OUT}/{name}_splash_{v}_anim.png')
    print(name, variants, 'variants')


if __name__ == '__main__':
    anim = os.environ.get('ANIM', '1') == '1'
    for n in (sys.argv[1:] or list(UNITS)):
        make_unit(n, anim=anim)
