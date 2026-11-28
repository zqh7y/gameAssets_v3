"""Ant hole (teleport for ants) in the map's drawing style: a little dirt mound with a dark hole, near-black outline
like the boxes, flat colours, a darker front edge on the mound and the hole's far wall seen inside."""
import numpy as np
from PIL import Image, ImageDraw

SS = 3
OUTLINE = (14, 6, 2)
MOUND = (186, 138, 90)
MOUND_DARK = (146, 102, 64)
HOLE = (34, 20, 10)
WALL = (118, 78, 46)
GRAIN = (150, 108, 70)


def _blob(cx, cy, rx, ry, shape, wob=0.05, n=90):
    k, ph = shape
    pts = []
    for i in range(n):
        t = 2 * np.pi * i / n
        r = 1 + wob * (np.sin(k * t + ph[0]) * 0.6 + np.sin((k + 2) * t + ph[1]) * 0.4)
        pts.append((cx + rx * r * np.cos(t), cy + ry * r * np.sin(t)))
    return pts


def draw_hole(w, h, seed=0):
    """w x h px; returns premultiplied RGBA float array"""
    rng = np.random.default_rng(seed)
    W, H = int(round(w * SS)), int(round(h * SS))
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy = W / 2, H * 0.54
    rx, ry = W * 0.40, H * 0.34
    o = 3.0 * SS
    shape = (int(rng.integers(3, 6)), rng.uniform(0, 2 * np.pi, 2))
    # a few small crumbs around the mound (drawn first, the mound overlaps them a little)
    for j in range(int(rng.integers(3, 5))):
        a = [0.22, 0.78, 0.5, 1.15][j] * np.pi + rng.uniform(-0.12, 0.12) * np.pi
        rr = rng.uniform(1.10, 1.2)
        px, py = cx + rx * rr * np.cos(a), cy + ry * rr * np.sin(a)
        s = rng.uniform(1.3, 2.1) * SS
        d.ellipse([px - s - 1.3 * SS, py - s - 1.3 * SS, px + s + 1.3 * SS, py + s + 1.3 * SS], fill=OUTLINE)
        d.ellipse([px - s, py - s, px + s, py + s], fill=MOUND)
    mound = _blob(cx, cy, rx, ry, shape)
    d.polygon(mound, fill=OUTLINE)
    inner = _blob(cx, cy, rx - o, ry - o, shape)
    d.polygon(inner, fill=MOUND_DARK)
    # lit top of the mound: the same shape lifted, so a darker front edge stays at the bottom
    top = [(x, y - 5 * SS) for x, y in _blob(cx, cy, rx - o, ry - o - 1.5 * SS, shape)]
    clip = Image.new('L', (W, H), 0)
    ImageDraw.Draw(clip).polygon(inner, fill=255)
    lit = Image.new('L', (W, H), 0)
    ImageDraw.Draw(lit).polygon(top, fill=255)
    lit = Image.fromarray(np.minimum(np.asarray(lit), np.asarray(clip)))
    img.paste(Image.new('RGBA', (W, H), MOUND + (255,)), (0, 0), lit)
    d = ImageDraw.Draw(img)
    # a few grains on the mound
    for _ in range(5):
        a = rng.uniform(0, 2 * np.pi)
        rr = rng.uniform(0.55, 0.85)
        px, py = cx + rx * rr * np.cos(a), cy - 3 * SS + ry * 0.8 * rr * np.sin(a)
        s = rng.uniform(0.9, 1.4) * SS
        d.ellipse([px - s, py - s, px + s, py + s], fill=GRAIN)
    # the hole: outline, dark inside, its far wall as a lighter band at the top
    hx, hy = cx, cy - 4 * SS
    hrx, hry = rx * 0.50, ry * 0.46
    d.ellipse([hx - hrx - 2.6 * SS, hy - hry - 2.6 * SS, hx + hrx + 2.6 * SS, hy + hry + 2.6 * SS], fill=OUTLINE)
    d.ellipse([hx - hrx, hy - hry, hx + hrx, hy + hry], fill=WALL)
    d.ellipse([hx - hrx, hy - hry + hry * 0.55, hx + hrx, hy + hry], fill=HOLE)
    hole_m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(hole_m).ellipse([hx - hrx, hy - hry, hx + hrx, hy + hry], fill=255)
    deep = Image.new('L', (W, H), 0)
    ImageDraw.Draw(deep).ellipse([hx - hrx * 0.98, hy - hry * 0.45, hx + hrx * 0.98, hy + hry * 1.25], fill=255)
    deep = Image.fromarray(np.minimum(np.asarray(deep), np.asarray(hole_m)))
    img.paste(Image.new('RGBA', (W, H), HOLE + (255,)), (0, 0), deep)
    img = img.resize((int(round(w)), int(round(h))), Image.LANCZOS)
    a = np.asarray(img).astype(float)
    al = a[..., 3:] / 255.0
    return np.dstack([a[..., :3] * al, al])


if __name__ == '__main__':
    import sys
    pm = draw_hole(84, 66, seed=int(sys.argv[2]) if len(sys.argv) > 2 else 3)
    bg = np.ones((90, 110, 3)) * np.array([216, 184, 144])
    y, x = 12, 13
    h_, w_ = pm.shape[:2]
    bg[y:y + h_, x:x + w_] = pm[..., :3] + bg[y:y + h_, x:x + w_] * (1 - pm[..., 3:])
    Image.fromarray(bg.astype(np.uint8)).resize((440, 360), Image.LANCZOS).save(sys.argv[1])
