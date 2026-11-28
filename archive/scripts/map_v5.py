"""Map v5: every bush comes from ONE Gemini sheet (same leaf texture), crates from the v4
render on top, so bushes run behind the crates. Renders one map per floor colour."""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi
sys.path.insert(0, '/home/claude/scripts')
from v4_layers import load, classify

RAW = '/home/claude/squished_assets/map_v3/gemini_map_v4_raw.png'
SHEET = '/home/claude/squished_assets/bush_set/bush_set_sheet.png'
OUT = '/home/claude/squished_assets/map_v3'
W, H = 768, 1376
CX0, CW, RY0, RH = -3.05, 59.55, 3.4, 59.6


def disk(r):
    y, x = np.ogrid[-r:r + 1, -r:r + 1]
    return x * x + y * y <= r * r


# ---------- crate layers from the v4 render (premultiplied RGBA float)
im, floor, diff = load(RAW)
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
    rgb = np.where(a3 > 0.02, (im - (1 - a3) * floor) / np.maximum(a3, 0.02), 0)
    ys, xs = np.where(m2)
    crates.append(dict(lay=np.dstack([np.clip(rgb, 0, 255) * a3, a]), x0=xs.min(), x1=xs.max(), y0=ys.min(), y1=ys.max()))
crates.sort(key=lambda c: (c['y0'], c['x0']))
for c in crates:
    print('crate x %d-%d y %d-%d' % (c['x0'], c['x1'], c['y0'], c['y1']))

# ---------- bush sprites from the sheet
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
    pm = np.dstack([np.clip(rgb, 0, 255) * a3, a])  # premultiplied
    ys, xs = np.where(a > 0.02)
    return pm[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def min_path(e):
    cost = e.copy(); back = np.zeros(e.shape, int)
    for y in range(1, e.shape[0]):
        for x in range(e.shape[1]):
            lo, hi = max(0, x - 1), min(e.shape[1], x + 2)
            k = lo + int(np.argmin(cost[y - 1, lo:hi]))
            cost[y, x] += cost[y - 1, k]; back[y, x] = k
    p = np.zeros(e.shape[0], int); p[-1] = int(np.argmin(cost[-1]))
    for y in range(e.shape[0] - 1, 0, -1):
        p[y - 1] = back[y, p[y]]
    return p


def extend(spr, c, E, ov=28):
    """make the sprite E px wider by repeating the band just left of column c (min-error cut)"""
    L = spr[:, :c + ov]
    R = spr[:, c - E:]
    A = L[:, -ov:]; B = R[:, :ov]
    path = min_path(((A - B) ** 2).sum(-1))
    out = np.zeros((spr.shape[0], L.shape[1] + R.shape[1] - ov, 4))
    out[:, :L.shape[1] - ov] = L[:, :-ov]
    out[:, L.shape[1]:] = R[:, ov:]
    for y in range(spr.shape[0]):
        w = np.clip((np.arange(ov) - path[y] + 1) / 2.0, 0, 1)[:, None]
        out[y, L.shape[1] - ov:L.shape[1]] = A[y] * (1 - w) + B[y] * w
    return out


def resize(pm, w, h):
    img = Image.fromarray(np.clip(np.dstack([pm[..., :3], pm[..., 3:] * 255]), 0, 255).astype(np.uint8), 'RGBa')
    img = img.resize((int(round(w)), int(round(h))), Image.LANCZOS)
    a = np.asarray(img).astype(float)
    return np.dstack([a[..., :3], a[..., 3:] / 255])


tall = cut(150, 450, 25, 445)
wide = cut(540, 1300, 65, 430)
hedge = cut(100, 1336, 470, 750)
print('sprites', tall.shape, wide.shape, hedge.shape)

placed = []  # (premultiplied sprite at map scale, x, y)
# tall bushes: outer side visible, inner part hidden behind the crate wall
TH = 132
tw = tall.shape[1] * TH / tall.shape[0]
tall_s = resize(tall, tw, TH)
for bottom in (483, 782):
    placed.append((tall_s, 106, bottom - TH))
    placed.append((tall_s[:, ::-1], W - 106 - tall_s.shape[1], bottom - TH))
# wide bushes between the standing walls, 12 px under each wall
WH = 120
sc = WH / wide.shape[0]
target_w = (543 - 225)
E = int(round(target_w / sc - wide.shape[1]))
wide_x = extend(wide, wide.shape[1] // 2, E) if E > 0 else wide
wide_s = resize(wide_x, target_w, WH)
for bottom in (486, 785):
    placed.append((wide_s, 225, bottom - WH))
# long hedge between the L walls
HH = 81
sc = HH / hedge.shape[0]
target_w = 603 - 166
E = int(round(target_w / sc - hedge.shape[1]))
h2 = extend(hedge, int(hedge.shape[1] * 0.36), E // 2)
h2 = extend(h2, int(h2.shape[1] * 0.66), E - E // 2)
hedge_s = resize(h2, target_w, HH)
placed.append((hedge_s, 166, 1019 - HH))

FLOORS = {
    'white': ((255, 255, 255), (247, 247, 247)),
    'sand': ((241, 228, 199), (234, 220, 189)),
    'grass': ((206, 228, 168), (197, 221, 157)),
    'stone': ((223, 229, 236), (213, 221, 229)),
    'mint': ((219, 239, 228), (209, 232, 219)),
}
cc = np.floor((np.arange(W) - CX0) / CW).astype(int)
rr = np.floor((np.arange(H) - RY0) / RH).astype(int)
par = ((rr[:, None] + cc[None, :]) % 2)[..., None]


def over(canvas, pm, x, y):
    h, w = pm.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + w), min(H, y + h)
    s = pm[y0 - y:y1 - y, x0 - x:x1 - x]
    canvas[y0:y1, x0:x1] = s[..., :3] + canvas[y0:y1, x0:x1] * (1 - s[..., 3:4])


outs = {}
for name, (lt, dk) in FLOORS.items():
    canvas = np.where(par == 0, np.array(lt, float), np.array(dk, float)) * np.ones((H, W, 3))
    for pm, x, y in placed:
        over(canvas, pm, int(round(x)), int(round(y)))
    for c in crates:
        a = c['lay'][..., 3:4]
        canvas = c['lay'][..., :3] + canvas * (1 - a)
    img = Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8))
    img.save(f'{OUT}/map_v5_{name}.png')
    outs[name] = img
    print('saved', name)

# side-by-side floor options
names = list(FLOORS)
tw_, th_ = 384, 688
board = Image.new('RGB', (len(names) * (tw_ + 20) + 20, th_ + 90), (40, 40, 40))
d = ImageDraw.Draw(board)
try:
    font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 34)
except Exception:
    font = ImageFont.load_default()
for i, nme in enumerate(names):
    x = 20 + i * (tw_ + 20)
    board.paste(outs[nme].resize((tw_, th_), Image.LANCZOS), (x, 70))
    label = f'{chr(65 + i)}  {nme.capitalize()}'
    tw2 = d.textlength(label, font=font)
    d.text((x + (tw_ - tw2) / 2, 16), label, fill=(255, 255, 255), font=font)
board.save(f'{OUT}/map_v5_floor_options.png')
print('board saved')
