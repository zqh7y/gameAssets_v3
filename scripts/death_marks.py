"""Death marks in the reference's brush-swash style: a few fat rounded strokes laid side by side
at about 45 degrees, one flat colour, soft edges, small notches where stroke ends are staggered.
Each unit gets its own colour and size; 3 shape variants each; a paint-in strip (strokes
brushed in one after another) for every variant."""
import os
import sys
import zlib
import numpy as np
from PIL import Image, ImageFilter

OUT = '/home/claude/squished_assets/marks'
os.makedirs(OUT, exist_ok=True)
SS = 4
UNITS = {     # colour, mark width in px (same scale as the animation frames)
    'cherry':      ((212, 58, 84), 250),
    'grape':       ((138, 90, 188), 250),
    'malina':      ((228, 86, 136), 250),
    'malina_mini': ((228, 86, 136), 185),
    'tomato':      ((236, 92, 56), 270),
    'potato':      ((240, 212, 132), 290),
    'avocado':     ((136, 188, 70), 290),
    'avocado_pit': ((126, 80, 48), 165),
    'ant_small':   ((74, 68, 80), 215),
    'ant_fast':    ((74, 68, 80), 235),
    'ant_strong':  ((74, 68, 80), 320),
    'ant_queen':   ((74, 68, 80), 340),
}
ALPHA = 0.90
VARIANTS = 3
PAINT_FRAMES = 8


def layout(seed, S):
    """list of strokes (x0, y0, x1, y1, radius): 3-4 long parallel brush strokes at ~45 degrees,
    merged in the middle, ends staggered so the outline gets the little notches"""
    rng = np.random.default_rng(seed)
    n = int(rng.choice([4, 4, 5]))
    th = np.deg2rad(45 + rng.uniform(-4, 4))
    u = np.array([np.cos(th), -np.sin(th)])           # along the stroke (up-right)
    v = np.array([np.sin(th), np.cos(th)])            # across
    w = S * rng.uniform(0.19, 0.21)
    gap = 0.84 * w
    strokes = []
    for i in range(n):
        p = (i - (n - 1) / 2) * gap
        edge = abs(p) / max(gap * (n - 1) / 2, 1e-6)
        L = S * (0.96 - 0.24 * edge ** 2) * rng.uniform(0.88, 1.06)
        a = rng.uniform(-0.13, 0.13) * S
        r = np.deg2rad(rng.uniform(-3, 3))
        uu = np.array([u[0] * np.cos(r) - u[1] * np.sin(r), u[0] * np.sin(r) + u[1] * np.cos(r)])
        c = p * v + a * u
        ww = w * rng.uniform(0.94, 1.05)
        half = (L - ww) / 2
        s0, s1 = c - half * uu, c + half * uu
        strokes.append((s0[0], s0[1], s1[0], s1[1], ww / 2))
    return strokes


def capsule_alpha(Hs, Ws, x0, y0, x1, y1, r, t=1.0):
    """soft capsule mask at SS resolution; t in 0..1 = how far the brush has travelled"""
    yy, xx = np.mgrid[0:Hs, 0:Ws].astype(float)
    ex, ey = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
    dx, dy = ex - x0, ey - y0
    L2 = dx * dx + dy * dy
    if L2 < 1e-9:
        d = np.hypot(xx - x0, yy - y0)
    else:
        s = np.clip(((xx - x0) * dx + (yy - y0) * dy) / L2, 0, 1)
        d = np.hypot(xx - (x0 + s * dx), yy - (y0 + s * dy))
    return np.clip(r - d + 0.5, 0, 1)


def render(strokes, color, progress=None, pad=10):
    """union of the strokes (max, so overlaps stay one flat colour), soft edges"""
    pts = np.array([[s[0], s[1]] for s in strokes] + [[s[2], s[3]] for s in strokes])
    rmax = max(s[4] for s in strokes)
    x_min, y_min = pts.min(0) - rmax - pad
    x_max, y_max = pts.max(0) + rmax + pad
    W, H = int(np.ceil(x_max - x_min)), int(np.ceil(y_max - y_min))
    a = np.zeros((H * SS, W * SS))
    for k, (x0, y0, x1, y1, r) in enumerate(strokes):
        t = 1.0 if progress is None else progress[k]
        if t <= 0:
            continue
        a = np.maximum(a, capsule_alpha(H * SS, W * SS, (x0 - x_min) * SS, (y0 - y_min) * SS,
                                        (x1 - x_min) * SS, (y1 - y_min) * SS, r * SS, t))
    img = Image.fromarray((a * 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)
    img = img.filter(ImageFilter.GaussianBlur(0.9))
    al = np.asarray(img).astype(float) / 255.0 * ALPHA
    rgba = np.zeros((H, W, 4), np.uint8)
    rgba[..., :3] = color
    rgba[..., 3] = (al * 255).astype(np.uint8)
    return Image.fromarray(rgba, 'RGBA'), (x_min, y_min)


def paint_progress(n, f, nf):
    """stroke k starts at frame k*0.75 and takes 2 frames to brush in"""
    out = []
    for k in range(n):
        start = k * (nf - 2.5) / max(n, 1)
        t = (f + 1 - start) / 2.0
        t = np.clip(t, 0, 1)
        out.append(1 - (1 - t) ** 2)            # ease-out brush stroke
    return out


def make_unit(name):
    color, S = UNITS[name]
    base_seed = zlib.crc32(name.encode()) % 10000
    for v in range(VARIANTS):
        strokes = layout(1000 + 37 * v + base_seed, S)
        img, origin = render(strokes, color)
        img.save(f'{OUT}/{name}_mark_{v}.png')
        # paint-in strip: every frame on the final mark's canvas so it does not move
        W, H = img.size
        frames = []
        for f in range(PAINT_FRAMES):
            prog = paint_progress(len(strokes), f, PAINT_FRAMES)
            fr, o2 = render(strokes, color, prog)
            canvas = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            canvas.alpha_composite(fr, (int(round(o2[0] - origin[0])), int(round(o2[1] - origin[1]))))
            frames.append(canvas)
        strip = Image.new('RGBA', (W * PAINT_FRAMES, H), (0, 0, 0, 0))
        for i, fr in enumerate(frames):
            strip.paste(fr, (i * W, 0))
        strip.save(f'{OUT}/{name}_mark_{v}_paint.png')
    print(name, 'mark', img.size)


if __name__ == '__main__':
    for n in (sys.argv[1:] or list(UNITS)):
        make_unit(n)
