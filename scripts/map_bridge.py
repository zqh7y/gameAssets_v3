"""Minimal wooden bridge in the boxes' drawing style: same near-black outline, same warm wood, dark-brown plank
lines and the boxes' grey-purple bottom strip. Planks run across the walking direction, one beam on each side."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SS = 3
OUTLINE = (14, 6, 2)
WOOD = (205, 160, 112)
WOOD_DARK = (165, 120, 82)       # side beams
LINE = (62, 20, 2)
GRAIN = (150, 106, 70)
STRIP = (96, 88, 90)


def _wob(rng, p, a=0.6):
    return (p[0] + rng.uniform(-a, a) * SS, p[1] + rng.uniform(-a, a) * SS)


def draw_bridge(w, h, seed=0, plank=14.0, beam=9.0, strip=5.0):
    """north-south bridge, w x h px (h includes the bottom strip); returns premultiplied RGBA float array"""
    rng = np.random.default_rng(seed)
    W, H = int(round(w * SS)), int(round(h * SS))
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    o = 3.0 * SS                              # outline width
    rad = 6 * SS
    st = strip * SS
    deck_b = H - st                           # bottom of the deck (top of the bottom strip)
    # silhouette: outline colour, then the inside is painted over it
    d.rounded_rectangle([0, 0, W - 1, H - 1], radius=rad, fill=OUTLINE)
    # bottom strip (the bridge's front edge, like the boxes)
    d.rounded_rectangle([o, deck_b - 2 * SS, W - 1 - o, H - 1 - o * 0.8], radius=rad * 0.6, fill=STRIP)
    # deck
    d.rounded_rectangle([o, o, W - 1 - o, deck_b - o * 0.6], radius=rad * 0.7, fill=WOOD)
    bw = beam * SS
    # planks: dark lines across, each plank a touch lighter or darker
    n = max(3, int(round((deck_b - o) / (plank * SS))))
    step = (deck_b - o * 1.6) / n
    for i in range(n):
        y0 = o + i * step
        shade = rng.uniform(-9, 7)
        col = tuple(int(np.clip(c + shade, 0, 255)) for c in WOOD)
        d.rectangle([o + bw, y0 + 1.2 * SS, W - 1 - o - bw, y0 + step - 1.0 * SS], fill=col)
        if i > 0:
            a, b = _wob(rng, (o + bw - SS, y0)), _wob(rng, (W - o - bw + SS, y0))
            d.line([a, b], fill=LINE, width=int(2.2 * SS))
        # one short grain stroke on most planks
        if rng.random() < 0.75:
            gx = rng.uniform(o + bw + 6 * SS, W - o - bw - 22 * SS)
            gy = y0 + step * rng.uniform(0.35, 0.65)
            gl = rng.uniform(10, 20) * SS
            d.line([_wob(rng, (gx, gy), 0.3), _wob(rng, (gx + gl, gy + rng.uniform(-1, 1) * SS), 0.3)],
                   fill=GRAIN, width=int(1.4 * SS))
    # side beams with their inner line
    for x0 in (o, W - 1 - o - bw):
        d.rectangle([x0, o, x0 + bw, deck_b - o * 0.6], fill=WOOD_DARK)
    for xl in (o + bw, W - 1 - o - bw):
        d.line([_wob(rng, (xl, o)), _wob(rng, (xl, deck_b - o * 0.6))], fill=LINE, width=int(2.4 * SS))
    # line between deck and bottom strip
    d.line([(o, deck_b - 2 * SS), (W - 1 - o, deck_b - 2 * SS)], fill=OUTLINE, width=int(2.2 * SS))
    img = img.resize((int(round(w)), int(round(h))), Image.LANCZOS)
    a = np.asarray(img).astype(float)
    al = a[..., 3:] / 255.0
    return np.dstack([a[..., :3] * al, al])


def shadow(w, h, spread=5):
    """soft dark shadow the bridge casts on the water at its sides"""
    W, H = int(round(w + 2 * spread)), int(round(h))
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).rectangle([spread - 2, 0, W - spread + 1, H], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(spread * 0.6))
    a = np.asarray(m).astype(float) / 255.0 * 0.35
    return np.dstack([np.zeros((H, W, 3)), a])
