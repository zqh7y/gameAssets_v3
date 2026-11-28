"""Map v6: every bush is built from ONE round Gemini bush (leafy all around, no flat bottom),
all at the same scale (same leaf size) and exactly as tall as the crates; bushes run behind
the crates. Floor: light brown earth checker with a fine hand-drawn grain."""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, '/home/claude/scripts')
from v4_layers import load, classify

RAW = '/home/claude/squished_assets/map_v3/gemini_map_v4_raw.png'
SHEET = '/home/claude/squished_assets/bush_set/bush_set3_sheet.png'
GROUND = '/home/claude/squished_assets/bush_set/ground_texture.png'
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/squished_assets/map_v3/map_v6.png'
LIGHT = tuple(int(v) for v in (sys.argv[2].split(',') if len(sys.argv) > 2 else (224, 199, 162)))
DARK = tuple(int(v) for v in (sys.argv[3].split(',') if len(sys.argv) > 3 else (216, 190, 152)))
W, H = 768, 1376
CX0, CW, RY0, RH = -3.05, 59.55, 3.4, 59.6


def disk(r):
    y, x = np.ogrid[-r:r + 1, -r:r + 1]
    return x * x + y * y <= r * r


# ---------- crate layers (premultiplied RGBA) from the v4 render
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

# ---------- the round bush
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
    for y in range(1, e.shape[0]):
        lo = np.r_[cost[y - 1, :1], cost[y - 1, :-1]]
        hi = np.r_[cost[y - 1, 1:], cost[y - 1, -1:]]
        stack = np.vstack([lo, cost[y - 1], hi])
        k = np.argmin(stack, 0)
        cost[y] += stack[k, np.arange(e.shape[1])]
        back[y] = np.clip(np.arange(e.shape[1]) + k - 1, 0, e.shape[1] - 1)
    p = np.zeros(e.shape[0], int); p[-1] = int(np.argmin(cost[-1]))
    for y in range(e.shape[0] - 1, 0, -1):
        p[y - 1] = back[y, p[y]]
    return p


def join(L, R, ov):
    """overlap L's last ov columns with R's first ov columns, min-error cut"""
    A = L[:, -ov:]; B = R[:, :ov]
    path = min_path(((A - B) ** 2).sum(-1))
    out = np.zeros((L.shape[0], L.shape[1] + R.shape[1] - ov, 4))
    out[:, :L.shape[1] - ov] = L[:, :-ov]
    out[:, L.shape[1]:] = R[:, ov:]
    for y in range(L.shape[0]):
        w = np.clip((np.arange(ov) - path[y] + 1) / 2.0, 0, 1)[:, None]
        out[y, L.shape[1] - ov:L.shape[1]] = A[y] * (1 - w) + B[y] * w
    return out


def extend(spr, c, E, ov=30):   # wider by E: repeat the band left of column c
    return join(spr[:, :c + ov], spr[:, c - E:], ov)


def shorten(spr, c, D, ov=30):  # narrower by D: drop D columns right of column c
    return join(spr[:, :c + ov], spr[:, c + D:], ov)


def to_width(spr, target, ov=30):
    w = spr.shape[1]
    if target < w:
        return shorten(spr, (w - (w - target)) // 2 - ov // 2, w - target, ov)
    while spr.shape[1] < target:
        E = min(170, target - spr.shape[1])
        frac = [0.38, 0.62, 0.5, 0.3, 0.7][int(spr.shape[1]) % 5]
        spr = extend(spr, int(spr.shape[1] * frac), E, ov)
    return spr


def to_height(spr, target, ov=30):
    t = np.transpose(spr, (1, 0, 2))
    t = to_width(t, target, ov)
    return np.transpose(t, (1, 0, 2))


def resize(pm, w, h):
    img = Image.fromarray(np.clip(np.dstack([pm[..., :3], pm[..., 3:] * 255]), 0, 255).astype(np.uint8), 'RGBa')
    img = img.resize((int(round(w)), int(round(h))), Image.LANCZOS)
    a = np.asarray(img).astype(float)
    return np.dstack([a[..., :3], a[..., 3:] / 255])


wideb = cut(300, 1085, 48, 420)     # Gemini's wide round bush
longb = cut(60, 1330, 466, 740)      # Gemini's long round bush (same picture, same leaves)
BH = 119                             # bush height on the map = crate height
S = BH / wideb.shape[0]              # one scale for every bush -> same leaf size
oval = wideb
TUCK = 30                       # px a bush runs behind a crate
print('wide', wideb.shape, 'long', longb.shape, 'scale', round(S, 3))

placed = []
# wide bushes: from behind the left wall to behind the right wall
wide = to_width(wideb, int(round((531 + TUCK - (237 - TUCK)) / S)))
wide_s = resize(wide, 531 + TUCK - (237 - TUCK), BH)
# small bushes on the outer side of each standing wall (round outer end, other end behind the wall)
small = to_width(oval, int(round((174 + TUCK - 108) / S)))
small_s = resize(small, 174 + TUCK - 108, BH)
for bottom in (480, 778):
    placed.append((wide_s if bottom < 600 else wide_s[:, ::-1], 237 - TUCK, bottom - BH))
    placed.append((small_s, 108, bottom - BH))
    placed.append((small_s[:, ::-1], W - 108 - small_s.shape[1], bottom - BH))
# long low bush between the L walls, same leaf size, ends behind the walls
HH = 74
hedge = to_height(longb[:, ::-1], int(round(HH / S)))
hedge = to_width(hedge, int(round((591 + TUCK - (178 - TUCK)) / S)))
hedge_s = resize(hedge, 591 + TUCK - (178 - TUCK), HH)
placed.append((hedge_s, 178 - TUCK, 1013 - HH))

# ---------- floor: light brown checker + fine grain from Gemini's crayon ground
gt = np.asarray(Image.open(GROUND).convert('L')).astype(float)
grain = gt - ndi.gaussian_filter(gt, 12)
cc = np.floor((np.arange(W) - CX0) / CW).astype(int)
rr = np.floor((np.arange(H) - RY0) / RH).astype(int)
par = ((rr[:, None] + cc[None, :]) % 2)[..., None]
canvas = np.where(par == 0, np.array(LIGHT, float), np.array(DARK, float)) + grain[..., None] * 1.6
canvas = canvas * np.ones((H, W, 3))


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
Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8)).save(OUT)
print('saved', OUT)
