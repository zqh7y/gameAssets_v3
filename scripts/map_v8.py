"""Map v8: trimmed hedge bushes from ONE Gemini hedge block (same leaves everywhere), each bush's
top and bottom edge lined up exactly with the crates next to it, bushes run behind the crates.
Floor: Gemini cartoon dirt (light brown) + faint tile checker."""
import sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
sys.path.insert(0, '/home/claude/scripts')
from v4_layers import load, classify

RAW = '/home/claude/squished_assets/map_v3/gemini_map_v4_raw.png'
SHEET = '/home/claude/squished_assets/bush_set/hedge_blocks_sheet.png'
DIRT = '/home/claude/squished_assets/bush_set/dirt_texture.png'
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/squished_assets/map_v3/map_v8.png'
HEDGE_SRC = sys.argv[2] if len(sys.argv) > 2 else 'long'
W, H = 768, 1376
CX0, CW, RY0, RH = -3.05, 59.55, 3.4, 59.6


def disk(r):
    y, x = np.ogrid[-r:r + 1, -r:r + 1]
    return x * x + y * y <= r * r


# ---------- crates (premultiplied RGBA layers) from the v4 render
im, floor0, diff = load(RAW)
obj, brown, green = classify(im, diff)
greenish = (im[..., 1] - im[..., 0] > 12) & (im[..., 1] > im[..., 2])
lab, n = ndi.label(ndi.binary_closing(brown, np.ones((7, 7))))
crates = []
for i in range(1, n + 1):
    m = ndi.binary_fill_holes(lab == i)
    if m.sum() < 300:
        continue
    down = np.zeros((13, 1), bool); down[6:] = True
    m2 = ndi.binary_dilation(m, disk(4)) | ndi.binary_dilation(ndi.binary_dilation(m, down), disk(3))
    m2 &= (diff > 6) & ~greenish
    core = ndi.binary_erosion(m2, iterations=2)
    a = np.clip((diff - 4) / 40, 0, 1) * m2
    a[core] = 1.0
    a3 = a[..., None]
    rgb = np.where(a3 > 0.02, (im - (1 - a3) * floor0) / np.maximum(a3, 0.02), 0)
    crates.append(np.dstack([np.clip(rgb, 0, 255) * a3, a]))

# ---------- hedge block sprites
sh = np.asarray(Image.open(SHEET).convert('RGB')).astype(float)
mn = sh.min(-1)


def cut(x0, x1, y0, y1):
    sub = ndi.binary_closing(mn[y0:y1, x0:x1] < 225, np.ones((5, 5)))
    lab_, n_ = ndi.label(sub)
    sizes = ndi.sum(sub, lab_, range(1, n_ + 1))
    m = ndi.binary_fill_holes(lab_ == np.argmax(sizes) + 1)
    ring = ndi.binary_dilation(m, iterations=2)
    core = ndi.binary_erosion(m, iterations=1)
    a = np.clip((255 - mn[y0:y1, x0:x1]) / 110, 0, 1) * ring
    a[core] = 1
    a3 = a[..., None]
    rgb = np.where(a3 > 0.02, (sh[y0:y1, x0:x1] - (1 - a3) * 255) / np.maximum(a3, 0.02), 0)
    pm = np.dstack([np.clip(rgb, 0, 255) * a3, a])
    ys, xs = np.where(a > 0.02)
    return pm[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def min_path(e):
    cost = e.copy(); back = np.zeros(e.shape, int)
    idx = np.arange(e.shape[1])
    for y in range(1, e.shape[0]):
        lo = np.r_[cost[y - 1, :1], cost[y - 1, :-1]]
        hi = np.r_[cost[y - 1, 1:], cost[y - 1, -1:]]
        st = np.vstack([lo, cost[y - 1], hi])
        k = np.argmin(st, 0)
        cost[y] += st[k, idx]
        back[y] = np.clip(idx + k - 1, 0, e.shape[1] - 1)
    p = np.zeros(e.shape[0], int); p[-1] = int(np.argmin(cost[-1]))
    for y in range(e.shape[0] - 1, 0, -1):
        p[y - 1] = back[y, p[y]]
    return p


def join(L, R, ov):
    A = L[:, -ov:]; B = R[:, :ov]
    path = min_path(((A - B) ** 2).sum(-1))
    out = np.zeros((L.shape[0], L.shape[1] + R.shape[1] - ov, 4))
    out[:, :L.shape[1] - ov] = L[:, :-ov]
    out[:, L.shape[1]:] = R[:, ov:]
    for y in range(L.shape[0]):
        w = np.clip((np.arange(ov) - path[y] + 1) / 2.0, 0, 1)[:, None]
        out[y, L.shape[1] - ov:L.shape[1]] = A[y] * (1 - w) + B[y] * w
    return out


def widen(spr, target, ov=40):
    k = 0
    while spr.shape[1] < target:
        E = min(int(spr.shape[1] * 0.3), target - spr.shape[1])
        c = int(spr.shape[1] * (0.42, 0.6, 0.5, 0.35, 0.68)[k % 5]); k += 1
        piece = spr[:, c - E:]
        if k % 2 == 0:  # mirror every other repeated band so the leaves don't repeat
            band = spr[:, c - E:c + ov][:, ::-1]
            piece = np.concatenate([band, spr[:, c + ov:]], 1)
        spr = join(spr[:, :c + ov], piece, ov)
    return spr


def narrow(spr, target, ov=40):
    D = spr.shape[1] - target
    c = (spr.shape[1] - D) // 2 - ov // 2
    return join(spr[:, :c + ov], spr[:, c + D:], ov)


def lower(spr, target, at, ov=40):  # remove rows below row `at` so the sprite is `target` tall
    D = spr.shape[0] - target
    t = np.transpose(spr, (1, 0, 2))
    t = join(t[:, :at + ov], t[:, at + D:], ov)
    return np.transpose(t, (1, 0, 2))


def resize(pm, w, h):
    img = Image.fromarray(np.clip(np.dstack([pm[..., :3], pm[..., 3:] * 255]), 0, 255).astype(np.uint8), 'RGBa')
    img = img.resize((int(round(w)), int(round(h))), Image.LANCZOS)
    a = np.asarray(img).astype(float)
    return np.dstack([a[..., :3], a[..., 3:] / 255])


def body(pm):
    """median top and bottom of the bush outline, over the middle 70% of its width"""
    a = pm[..., 3] > 0.5
    w = a.shape[1]
    tops, bots = [], []
    for x in range(int(w * 0.15), int(w * 0.85)):
        c = np.where(a[:, x])[0]
        if len(c):
            tops.append(c.min()); bots.append(c.max())
    return float(np.median(tops)), float(np.median(bots))


block5 = cut(530, 1300, 40, 445)    # Gemini's 5x2 hedge block (gives the scale)
longb = cut(20, 1365, 485, 755)      # Gemini's long hedge block (same picture, leaves all over)
t0, b0 = body(block5)
S = (479 - 359) / (b0 - t0)          # crate height / bush body height -> one scale for all bushes


def taller(spr, add, ov=40):
    # duplicate a band of rows (picked where both overlaps hold the fewest leaf marks)
    tt, bb = body(spr)
    dark = (spr[..., :3].min(-1) < 90 * np.maximum(spr[..., 3], 1e-3)) & (spr[..., 3] > 0.9)
    inner = ndi.binary_erosion(spr[..., 3] > 0.5, iterations=14)
    rd = (dark & inner).sum(1).astype(float)
    best = None
    for at in range(int(tt + 12 + add), int(bb - ov - 12)):
        cost = rd[at:at + ov].sum() + rd[at - add:at - add + ov].sum()
        if best is None or cost < best[0]:
            best = (cost, at)
    at = best[1]
    t = np.transpose(spr, (1, 0, 2))
    t = join(t[:, :at + ov], t[:, at - add:], ov)
    return np.transpose(t, (1, 0, 2))


tl, bl = body(longb)
block = longb
while body(block)[1] - body(block)[0] < (b0 - t0) - 1:
    block = taller(block, int(min(110, (b0 - t0) - (body(block)[1] - body(block)[0]))))
print('tall long block body', body(block)[1] - body(block)[0], 'target', b0 - t0)
print('scale', round(S, 3))

TUCK = 9      # bushes only touch the boxes, they no longer go behind them
placed = []


def place(spr_src, x0, x1, top, bottom):
    """scale with S, then put the bush so its median top/bottom sit on top/bottom"""
    spr = resize(spr_src, (x1 - x0), spr_src.shape[0] * S)
    tt, bb = body(spr)
    f = (bottom - top) / (bb - tt)       # tiny vertical fix so top AND bottom both line up
    if abs(f - 1) > 0.01:
        spr = resize(spr_src, (x1 - x0), spr_src.shape[0] * S * f)
        tt, bb = body(spr)
    y = int(round(top - tt))
    placed.append((spr, x0, y))
    return tt, bb, y


for top, bottom in ((359, 479), (656, 776)):
    mid = widen(block, int(round((530 + TUCK - (237 - TUCK)) / S)))
    r = place(mid if top < 600 else mid[:, ::-1], 237 - TUCK, 530 + TUCK, top, bottom)
    print('middle bush row', top, '-> body', round(r[0] + r[2]), round(r[1] + r[2]), 'target', top, bottom)
    side = narrow(block, int(round((65 + TUCK) / S)))
    r = place(side, 173 + TUCK - (65 + TUCK), 173 + TUCK, top, bottom)
    print('side bush row', top, '-> body', round(r[0] + r[2]), round(r[1] + r[2]))
    sw, sx, sy = placed[-1]
    placed.append((sw[:, ::-1], W - sx - sw.shape[1], sy))

# bottom bush between the L walls, 3 ways (env BOTTOM): legs = row 16 between the L legs,
# full = both rows between the L walls, arms = row 15 between the L arms (level with the arms)
import os
mode = os.environ.get('BOTTOM', 'legs')
if mode == 'full':
    HT, HB, X0, X1, src = 894, 1013, 178 - 20, 591 + 20, block
elif mode == 'arms':
    HT, HB, X0, X1, src = 894, 954, 237 - TUCK, 530 + TUCK, longb   # between the L tops, level with them
else:
    HT, HB, X0, X1, src = 955, 1016, 178 - 20, 591 + 20, longb
t1, b1 = body(src)
if src is longb:
    need = int(round((HB - HT) / S + t1 + (src.shape[0] - b1)))
    dark = (src[..., :3].min(-1) < 90 * np.maximum(src[..., 3], 1e-3)) & (src[..., 3] > 0.9)
    inner = ndi.binary_erosion(src[..., 3] > 0.5, iterations=14)
    rowdark = (dark & inner).sum(1).astype(float)
    D = src.shape[0] - need
    best = None
    for at in range(int(t1 + 12), int(b1 - D - 52)):
        cost = rowdark[at:at + 40].sum() + rowdark[at + D:at + D + 40].sum()
        if best is None or cost < best[0]:
            best = (cost, at)
    src = lower(src, need, at=best[1])
tw = X1 - X0
hedge = widen(src, int(round(tw / S))) if src.shape[1] * S < tw else narrow(src, int(round(tw / S)))
r = place(hedge[:, ::-1] if mode == 'full' else hedge, X0, X1, HT, HB)
print('bottom bush', mode, '-> body', round(r[0] + r[2]), round(r[1] + r[2]), 'target', HT, HB)

# ---------- floor: light brown cartoon dirt + faint tiles
dirt = np.asarray(Image.open(DIRT).convert('RGB')).astype(float)
target_mean = np.array([216.0, 184.0, 144.0])
dirt = target_mean + (dirt - dirt.reshape(-1, 3).mean(0)) * 0.9
cc = np.floor((np.arange(W) - CX0) / CW).astype(int)
rr = np.floor((np.arange(H) - RY0) / RH).astype(int)
par = ((rr[:, None] + cc[None, :]) % 2)[..., None]
canvas = dirt * np.where(par == 0, 1.0, 0.965)


def over(canvas, pm, x, y):
    h, w = pm.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + w), min(H, y + h)
    s = pm[y0 - y:y1 - y, x0 - x:x1 - x]
    canvas[y0:y1, x0:x1] = s[..., :3] + canvas[y0:y1, x0:x1] * (1 - s[..., 3:4])


for pm, x, y in placed:
    over(canvas, pm, int(round(x)), int(round(y)))
for lay in crates:
    canvas = lay[..., :3] + canvas * (1 - lay[..., 3:4])
out = Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8))
out.save(OUT)
# check image: red lines on the crate tops/bottoms
chk = out.copy(); d = ImageDraw.Draw(chk)
for y in (359, 479, 656, 776, 894, 954):
    d.line([(0, y), (W, y)], fill=(255, 0, 0), width=1)
chk.save(OUT.replace('.png', '_check.png'))
print('saved', OUT)
