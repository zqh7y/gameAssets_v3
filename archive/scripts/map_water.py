"""Brawl Stars-style water in the map's drawing style.
Every 'w' tile is one water block; touching blocks melt into one body of water (outer corners rounded,
inner corners filled), drawn like the approved pond: dark outline, darker blue edge band, a deep inner wall
along the top edge (the water sits lower than the floor, so you see its far bank), lighter ripples.
Water tiles on the screen edge run on past it (no outline along the screen edge)."""
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

SS = 2
OUTLINE = (40, 36, 24)          # same family as the pond Gemini drew
RIM = (132, 128, 100)            # muddy bank
NAVY = (48, 70, 104)
BAND = (82, 116, 156)            # inner wall / edge band
LINE = (36, 70, 129)
WATER = (95, 164, 204)
DEEP = (72, 118, 180)
RIPPLE = (140, 205, 238)


def render_water(grid, W, H, tx, ty, seed=11):
    """grid: 2-D array of tile codes; returns a premultiplied RGBA float layer (H, W, 4) or None"""
    cells = list(zip(*np.where(np.isin(grid, ['w', 'b']))))       # water runs on under bridges
    if not cells:
        return None
    R_, C_ = grid.shape
    P = 40 * SS
    W2, H2 = W * SS + 2 * P, H * SS + 2 * P
    m = np.zeros((H2, W2), bool)
    for r, c in cells:
        x0, x1 = tx(c) * SS + P, tx(c + 1) * SS + P
        y0, y1 = ty(r) * SS + P, ty(r + 1) * SS + P
        if c == 0:
            x0 = 0
        if c == C_ - 1:
            x1 = W2
        if r == 0:
            y0 = 0
        if r == R_ - 1:
            y1 = H2
        m[int(round(y0)):int(round(y1)), int(round(x0)):int(round(x1))] = True
    # round the outer corners, fill the inner ones
    R1, R2 = 11 * SS, 8 * SS
    m = ndi.distance_transform_edt(~(ndi.distance_transform_edt(m) > R1)) <= R1
    m = ndi.distance_transform_edt(ndi.distance_transform_edt(~m) <= R2) > R2
    # hand-drawn wobble of the outline
    rng = np.random.default_rng(seed)
    noise = ndi.gaussian_filter(rng.standard_normal((H2, W2)), 9 * SS)
    noise *= 1.0 * SS / (noise.std() + 1e-9)
    sd = ndi.distance_transform_edt(~m) - ndi.distance_transform_edt(m)
    m = (sd + noise) < 0
    d_in = ndi.distance_transform_edt(m)
    # how far each water pixel is below the top edge of its water (same column)
    top_run = np.zeros((H2, W2), np.float32)
    run = np.zeros(W2, np.float32)
    for y in range(H2):
        run = (run + 1) * m[y]
        top_run[y] = run
    k = SS
    col = np.empty((H2, W2, 3), np.float32)
    col[:] = WATER
    # deeper water right under the top wall, fading down
    wall_end = 17 * k
    deep = np.clip(1 - (top_run - wall_end) / (16 * k), 0, 1) * (top_run >= wall_end)
    col = col * (1 - deep[..., None] * 0.8) + np.array(DEEP, np.float32) * (deep[..., None] * 0.8)
    # edge rings, from the outside in: outline, bank, navy line, edge band, blue line
    col[d_in < 14 * k] = LINE
    col[d_in < 12 * k] = BAND
    col[d_in < 10 * k] = NAVY
    col[d_in < 8 * k] = RIM
    # the top: the bank and the water's inner wall are seen from the front, so they run deeper
    top = (top_run < wall_end + 2 * k) & (d_in >= 8 * k)
    col[top & (top_run < wall_end + 2 * k)] = LINE
    col[top & (top_run < wall_end)] = BAND
    col[top & (top_run < 10 * k)] = NAVY
    col[(top_run < 8 * k) & (d_in >= 3 * k)] = RIM
    col[d_in < 3 * k] = OUTLINE
    img = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8))
    dr = ImageDraw.Draw(img)
    # ripples: one or two short light strokes per tile, only on the open water surface
    for r, c in cells:
        rr = np.random.default_rng(seed * 1000 + r * 37 + c)
        for _ in range(1 if rr.random() < 0.7 else 2):
            for _try in range(12):
                cx = (tx(c) + rr.uniform(0.2, 0.8) * (tx(c + 1) - tx(c))) * SS + P
                cy = (ty(r) + rr.uniform(0.25, 0.85) * (ty(r + 1) - ty(r))) * SS + P
                L = rr.uniform(16, 26) * SS
                ix, iy = int(cx), int(cy)
                if 0 <= iy < H2 and 0 <= ix < W2 and d_in[iy, ix] > 20 * SS and top_run[iy, ix] > 32 * SS \
                        and d_in[iy, max(0, ix - int(L / 2))] > 16 * SS and d_in[iy, min(W2 - 1, ix + int(L / 2))] > 16 * SS:
                    bend = rr.uniform(-0.35, 0.35)
                    ts = np.linspace(-0.5, 0.5, 14)
                    pts = [(cx + t * L, cy + bend * L * (t * t - 0.25) * 2) for t in ts]
                    dr.line(pts, fill=RIPPLE, width=int(2.6 * SS), joint='curve')
                    for p in (pts[0], pts[-1]):
                        rad = 1.3 * SS
                        dr.ellipse([p[0] - rad, p[1] - rad, p[0] + rad, p[1] + rad], fill=RIPPLE)
                    break
    rgb = np.asarray(img).astype(np.float32)
    a = m.astype(np.float32)
    pm = np.dstack([rgb * a[..., None], a])[P:P + H * SS, P:P + W * SS]
    pm_img = [Image.fromarray(np.clip(pm[..., k], 0, 255 if k < 3 else 1).astype(np.float32), 'F').resize((W, H), Image.LANCZOS)
              for k in range(4)]
    out = np.dstack([np.asarray(p) for p in pm_img])
    out[..., 3] = np.clip(out[..., 3], 0, 1)
    out[..., :3] = np.clip(out[..., :3], 0, 255 * out[..., 3:4])
    return out
