"""Round death splashes in the brush style: a round core, fat rounded strokes shooting out from
the middle whose round tips make a bumpy circle, and a few drops around it. One flat colour,
soft edges. Splash animation (24 fps): impact pop with overshoot, strokes shoot out and settle,
drops fly out and land with a little squash, a quick bright flash on impact that settles to
the unit's colour, then a small bounce of the whole splash."""
import os
import sys
import zlib
import numpy as np
from PIL import Image, ImageFilter

OUT = '/home/claude/squished_assets/marks'
os.makedirs(OUT, exist_ok=True)
SS = 3
ALPHA = 0.90
NF = 14            # frames of the splash animation, 24 fps
VARIANTS = 3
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


def design(seed, S):
    rng = np.random.default_rng(seed)
    core = 0.30 * S
    k = int(rng.choice([8, 9, 9, 10]))
    base = rng.uniform(0, 2 * np.pi)
    fingers = []
    for i in range(k):
        ang = base + 2 * np.pi * i / k + rng.uniform(-0.16, 0.16)
        w = S * rng.uniform(0.17, 0.21)
        tip = S * rng.uniform(0.40, 0.47)                # centre -> outer edge of the round tip
        fingers.append(dict(ang=ang, w=w, tip=tip, delay=rng.uniform(0.0, 0.10)))
    drops = []
    nd = int(rng.integers(3, 6))
    gaps = sorted(rng.choice(k, size=nd, replace=False))
    for g in gaps:
        a0 = base + 2 * np.pi * (g + 0.5) / k + rng.uniform(-0.12, 0.12)
        drops.append(dict(ang=a0, dist=S * rng.uniform(0.53, 0.63), r=S * rng.uniform(0.035, 0.060),
                          delay=rng.uniform(0.06, 0.16)))
    return dict(core=core, fingers=fingers, drops=drops, S=S)


def ease_out_back(t, s=2.2):
    t = np.clip(t, 0, 1)
    return 1 + (s + 1) * (t - 1) ** 3 + s * (t - 1) ** 2


def ease_out(t):
    t = np.clip(t, 0, 1)
    return 1 - (1 - t) ** 3


def state(D, tau):
    """shapes at animation time tau (0..1); tau=None -> final"""
    final = tau is None
    t = 1.0 if final else tau
    shapes = []                                   # ('disc', x, y, r) or ('cap', x0, y0, x1, y1, r)
    # core: pop with overshoot
    c = 1.0 if final else float(np.interp(t, [0, 0.06, 0.14, 0.22, 0.32, 1.0], [0.30, 0.85, 1.14, 0.96, 1.0, 1.0]))
    shapes.append(('disc', 0.0, 0.0, D['core'] * c))
    for f in D['fingers']:
        g = 1.0 if final else ease_out_back((t - 0.04 - f['delay']) / 0.30, 1.8)
        if g <= 0:
            continue
        r = f['w'] / 2
        length = max(0.0, (f['tip'] - r) * g)
        ux, uy = np.cos(f['ang']), np.sin(f['ang'])
        shapes.append(('cap', 0.0, 0.0, ux * length, uy * length, r * min(1.0, 0.55 + 0.45 * g)))
    for dr in D['drops']:
        if final:
            p, squash, flying = 1.0, 1.0, False
        else:
            u = (t - 0.08 - dr['delay']) / 0.28
            if u <= 0:
                continue
            p = ease_out(u)
            flying = u < 1
            landed = (t - 0.08 - dr['delay'] - 0.28) / 0.12
            squash = 1.0 if flying else float(np.interp(landed, [0, 0.5, 1], [1.25, 0.92, 1.0]))
        ux, uy = np.cos(dr['ang']), np.sin(dr['ang'])
        start = D['core'] * 0.8
        dist = start + (dr['dist'] - start) * p
        x, y = ux * dist, uy * dist
        if flying:
            # teardrop in flight: round head, short thin tail behind it
            tail = min(dist - start, 2.2 * dr['r'])
            for j in range(7):                       # overlapping discs taper into a teardrop
                q = j / 6
                shapes.append(('disc', x - ux * tail * q, y - uy * tail * q, dr['r'] * (0.95 - 0.62 * q)))
        else:
            shapes.append(('disc', x, y, dr['r'] * squash))
    # small bounce of the whole splash after the strokes land
    bounce = 1.0 if final else float(np.interp(t, [0, 0.38, 0.50, 0.62, 0.74, 1.0], [1.0, 1.0, 1.035, 0.985, 1.0, 1.0]))
    flash = 0.0 if final else float(np.interp(t, [0, 0.10, 0.30, 1.0], [0.45, 0.35, 0.0, 0.0]))
    return shapes, bounce, flash


def rasterize(shapes, bounce, size, centre):
    W, H = size
    Hs, Ws = H * SS, W * SS
    yy, xx = np.mgrid[0:Hs, 0:Ws].astype(float)
    cx, cy = centre[0] * SS, centre[1] * SS
    a = np.zeros((Hs, Ws))
    for sh in shapes:
        if sh[0] == 'disc':
            _, x, y, r = sh
            x, y, r = cx + x * bounce * SS, cy + y * bounce * SS, r * bounce * SS
            d = np.hypot(xx - x, yy - y)
        else:
            _, x0, y0, x1, y1, r = sh
            x0, y0 = cx + x0 * bounce * SS, cy + y0 * bounce * SS
            x1, y1 = cx + x1 * bounce * SS, cy + y1 * bounce * SS
            r = r * bounce * SS
            dx, dy = x1 - x0, y1 - y0
            L2 = dx * dx + dy * dy
            if L2 < 1e-9:
                d = np.hypot(xx - x0, yy - y0)
            else:
                s = np.clip(((xx - x0) * dx + (yy - y0) * dy) / L2, 0, 1)
                d = np.hypot(xx - (x0 + s * dx), yy - (y0 + s * dy))
        a = np.maximum(a, np.clip(r - d + 0.5, 0, 1))
    img = Image.fromarray((a * 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)
    return np.asarray(img.filter(ImageFilter.GaussianBlur(0.8))).astype(float) / 255.0


def to_rgba(al, color, flash=0.0):
    H, W = al.shape
    c = np.array(color, float) * (1 - flash) + 255.0 * flash
    rgba = np.zeros((H, W, 4), np.uint8)
    rgba[..., :3] = np.clip(c, 0, 255).astype(np.uint8)
    rgba[..., 3] = (np.clip(al, 0, 1) * ALPHA * 255).astype(np.uint8)
    return Image.fromarray(rgba, 'RGBA')


def make_unit(name):
    color, S = UNITS[name]
    seed0 = zlib.crc32(name.encode()) % 10000
    for v in range(VARIANTS):
        D = design(seed0 + 101 * v, S)
        size = int(np.ceil(1.42 * S)) + 12           # room for the bounce and the drops
        W = H = size
        centre = (W / 2, H / 2)
        shapes, b, fl = state(D, None)
        to_rgba(rasterize(shapes, b, (W, H), centre), color).save(f'{OUT}/{name}_splash_{v}.png')
        strip = Image.new('RGBA', (W * NF, H), (0, 0, 0, 0))
        for f in range(NF):
            tau = (f + 1) / NF
            shapes, b, fl = state(D, tau)
            strip.paste(to_rgba(rasterize(shapes, b, (W, H), centre), color, fl), (f * W, 0))
        strip.save(f'{OUT}/{name}_splash_{v}_anim.png')
    print(name, 'splash frame', (W, H))


if __name__ == '__main__':
    for n in (sys.argv[1:] or list(UNITS)):
        make_unit(n)
