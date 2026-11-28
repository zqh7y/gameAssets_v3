"""Map v15: bushes meet the boxes edge to edge, no bush runs behind a box any more.
- Every bush end that touches a box is cut straight and tucked only under the box's own
  black outline (3 px), and the last few px of the bush bend so its top and bottom edge end
  exactly on the box's top and bottom corners.
- The bottom bush sits in the corner of each L wall: pressed flat under the L's top part and
  flush against the L's leg, the same height as the leg.
- Box layers now keep their full bottom outline (it was cut 2-3 px short before).
usage: map_v14.py out.png"""
import sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
sys.path.insert(0, '/home/claude/scripts')
from v4_layers import load, classify

RAW = '/home/claude/squished_assets/map_v3/gemini_map_v4_raw.png'
SHEET = '/home/claude/squished_assets/bush_set/hedge_blocks_sheet.png'
DIRT = '/home/claude/squished_assets/bush_set/dirt_texture.png'
OUT = sys.argv[1]
W, H = 768, 1376
CX0, CW, RY0, RH = -3.05, 59.55, 3.4, 59.6
TUCK = 3      # px a bush goes under the box's black outline (hides the straight cut)
ZONE = 18     # px over which a bush edge bends onto the box corner


def disk(r):
    y, x = np.ogrid[-r:r + 1, -r:r + 1]
    return x * x + y * y <= r * r


# ---------------- boxes
im, floor0, diff = load(RAW)
obj, brown, green = classify(im, diff)
greenish = (im[..., 1] - im[..., 0] > 12) & (im[..., 1] > im[..., 2])
dark = (im.min(-1) < 120) & ~greenish
lab, n = ndi.label(ndi.binary_closing(brown, np.ones((7, 7))))
crates = []
for i in range(1, n + 1):
    m = ndi.binary_fill_holes(lab == i)
    if m.sum() < 300:
        continue
    down = np.zeros((13, 1), bool); down[6:] = True
    m2 = ndi.binary_dilation(m, disk(4)) | ndi.binary_dilation(ndi.binary_dilation(m, down), disk(3))
    m2 &= (diff > 6) & ~greenish
    # keep the full black outline: extend each column down (<=4 px) and each row sideways
    # (1 px) through dark outline pixels
    ext = m2.copy()
    cols = np.where(m2.any(0))[0]
    for x in cols:
        yb = np.where(m2[:, x])[0].max()
        for k in range(1, 5):
            if yb + k < H and dark[yb + k, x]:
                ext[yb + k, x] = True
            else:
                break
    rows = np.where(m2.any(1))[0]
    for y in rows:
        xs_ = np.where(m2[y])[0]
        for xe, step in ((xs_.max(), 1), (xs_.min(), -1)):
            if 0 <= xe + step < W and dark[y, xe + step]:
                ext[y, xe + step] = True
    m2 = ext
    core = ndi.binary_erosion(m2, iterations=2)
    a = np.clip((diff - 4) / 40, 0, 1) * m2
    a[core] = 1.0
    a[m2 & dark] = 1.0
    # the outer 2 px of a box are its black outline fading into the old white floor:
    # give those pixels outline colour with alpha = how dark they are (no light fringe)
    ring = m2 & ~core
    lum = im.mean(-1)
    fl = floor0.mean(-1)
    a_ring = np.clip((fl - lum) / np.maximum(fl - 12, 1), 0, 1)
    a = np.where(ring, a_ring, a)
    im_c = im.copy()
    im_c[ring] = (14, 9, 5)
    # remove small dark specks stuck to the box sides (bits of the old bush outline)
    clean = ndi.binary_opening(a > 0.5, disk(2))
    a[~ndi.binary_dilation(clean, iterations=1)] = 0
    a3 = a[..., None]
    rgb = np.where(a3 > 0.02, (im - (1 - a3) * floor0) / np.maximum(a3, 0.02), 0)
    rgb = np.where(ring[..., None], im_c, rgb)
    crates.append(dict(lay=np.dstack([np.clip(rgb, 0, 255) * a3, a]), mask=a > 0.5))


def bbox(mk):
    ys, xs = np.where(mk)
    return xs.min(), xs.max(), ys.min(), ys.max()


def straighten(c):
    """clip a box layer to its straight outer edges: the median edge position along each
    straight side, so bits of the old bush outline stuck to a side are cut away"""
    a = c['lay'][..., 3]
    mk = a > 0.5
    x0, x1, y0, y1 = bbox(mk)
    keep = np.ones_like(mk)
    if y1 - y0 < 140 and x1 - x0 < 90:          # standing box: a plain rectangle
        rows = range(y0 + 12, y1 - 12)
        L = int(np.median([np.where(mk[y])[0].min() for y in rows]))
        R = int(np.median([np.where(mk[y])[0].max() for y in rows]))
        cols = range(x0 + 12, x1 - 12)
        T = int(np.median([np.where(mk[:, x])[0].min() for x in cols]))
        B = int(np.median([np.where(mk[:, x])[0].max() for x in cols]))
        keep[:, :L] = False; keep[:, R + 1:] = False
        keep[:T] = False; keep[B + 1:] = False
    elif 880 < y0 < 910:                          # L wall: leg side, arm bottom, arm end, leg bottom
        left = x0 < W / 2
        legrows = range(975, 1005)
        armcols = range(200, 230) if left else range(540, 568)
        armrows = range(905, 945)
        legcols = range(125, 165) if left else range(605, 645)
        if left:
            leg_in = int(np.median([np.where(mk[y])[0].max() for y in legrows]))
            arm_end = int(np.median([np.where(mk[y])[0].max() for y in armrows]))
        else:
            leg_in = int(np.median([np.where(mk[y])[0].min() for y in legrows]))
            arm_end = int(np.median([np.where(mk[y])[0].min() for y in armrows]))
        arm_bot = int(np.median([np.where(mk[:, x])[0].max() for x in armcols]))
        leg_bot = int(np.median([np.where(mk[:, x])[0].max() for x in legcols]))
        if left:
            keep[arm_bot + 1:, leg_in + 1:] = False
            keep[:, arm_end + 1:] = False
            keep[leg_bot + 1:, :] = False
        else:
            keep[arm_bot + 1:, :leg_in] = False
            keep[:, :arm_end] = False
            keep[leg_bot + 1:, :] = False
    else:
        return
    lay = c['lay']
    lay[~keep] = 0
    c['mask'] = lay[..., 3] > 0.5


for c in crates:
    straighten(c)

boxes = {}
for c in crates:
    x0, x1, y0, y1 = bbox(c['mask'])
    if 340 < y0 < 380:
        boxes['A' + ('L' if x0 < W / 2 else 'R')] = (x0, x1, y0, y1)
    elif 640 < y0 < 680:
        boxes['B' + ('L' if x0 < W / 2 else 'R')] = (x0, x1, y0, y1)
    elif 880 < y0 < 910:
        mk = c['mask']
        if x0 < W / 2:
            leg_in = np.where(mk[975:1005].any(0))[0].max()
            arm_end = np.where(mk[905:945].any(0))[0].max()
            arm_bot = np.where(mk[:, 205:230].any(1))[0].max()
            leg_bot = np.where(mk[:, 125:165].any(1))[0].max()
            boxes['LL'] = dict(leg_in=leg_in, arm_end=arm_end, arm_bot=arm_bot, leg_bot=leg_bot, top=y0)
        else:
            leg_in = np.where(mk[975:1005].any(0))[0].min()
            arm_end = np.where(mk[905:945].any(0))[0].min()
            arm_bot = np.where(mk[:, 540:565].any(1))[0].max()
            leg_bot = np.where(mk[:, 605:645].any(1))[0].max()
            boxes['LR'] = dict(leg_in=leg_in, arm_end=arm_end, arm_bot=arm_bot, leg_bot=leg_bot, top=y0)
for k in sorted(boxes):
    print('box', k, boxes[k])

# ---------------- bush art (one Gemini hedge drawing)
sh = np.asarray(Image.open(SHEET).convert('RGB')).astype(float)
mn = sh.min(-1)


def cut(x0, x1, y0, y1):
    sub = ndi.binary_closing(mn[y0:y1, x0:x1] < 225, np.ones((5, 5)))
    lab_, n_ = ndi.label(sub)
    sizes = ndi.sum(sub, lab_, range(1, n_ + 1))
    mk = ndi.binary_fill_holes(lab_ == np.argmax(sizes) + 1)
    ring = ndi.binary_dilation(mk, iterations=2)
    core = ndi.binary_erosion(mk, iterations=1)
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
        if k % 2 == 0:
            band = spr[:, c - E:c + ov][:, ::-1]
            piece = np.concatenate([band, spr[:, c + ov:]], 1)
        spr = join(spr[:, :c + ov], piece, ov)
    return spr


def body(pm):
    """median top and bottom of the bush outline over the middle 70% of its width"""
    a = pm[..., 3] > 0.5
    w = a.shape[1]
    tops, bots = [], []
    for x in range(int(w * 0.15), int(w * 0.85)):
        c = np.where(a[:, x])[0]
        if len(c):
            tops.append(c.min()); bots.append(c.max())
    return float(np.median(tops)), float(np.median(bots))


def rowcut(spr, D, ov=40):
    """remove D rows from the middle band (where the overlaps hold the fewest leaf marks)"""
    t1, b1 = body(spr)
    dk = (spr[..., :3].min(-1) < 90 * np.maximum(spr[..., 3], 1e-3)) & (spr[..., 3] > 0.9)
    inner = ndi.binary_erosion(spr[..., 3] > 0.5, iterations=14)
    rd = (dk & inner).sum(1).astype(float)
    best = None
    for at in range(int(t1 + 12), int(b1 - D - ov - 12)):
        cost = rd[at:at + ov].sum() + rd[at + D:at + D + ov].sum()
        if best is None or cost < best[0]:
            best = (cost, at)
    t = np.transpose(spr, (1, 0, 2))
    t = join(t[:, :best[1] + ov], t[:, best[1] + D:], ov)
    return np.transpose(t, (1, 0, 2))


def rowadd(spr, add, ov=40):
    tt, bb = body(spr)
    dk = (spr[..., :3].min(-1) < 90 * np.maximum(spr[..., 3], 1e-3)) & (spr[..., 3] > 0.9)
    inner = ndi.binary_erosion(spr[..., 3] > 0.5, iterations=14)
    rd = (dk & inner).sum(1).astype(float)
    best = None
    for at in range(int(tt + 12 + add), int(bb - ov - 12)):
        cost = rd[at:at + ov].sum() + rd[at - add:at - add + ov].sum()
        if best is None or cost < best[0]:
            best = (cost, at)
    t = np.transpose(spr, (1, 0, 2))
    t = join(t[:, :best[1] + ov], t[:, best[1] - add:], ov)
    return np.transpose(t, (1, 0, 2))


def resize(pm, w, h):
    img = Image.fromarray(np.clip(np.dstack([pm[..., :3], pm[..., 3:] * 255]), 0, 255).astype(np.uint8), 'RGBa')
    img = img.resize((max(1, int(round(w))), max(1, int(round(h)))), Image.LANCZOS)
    a = np.asarray(img).astype(float)
    return np.dstack([a[..., :3], a[..., 3:] / 255])


block5 = cut(530, 1300, 40, 445)
longb = cut(20, 1365, 485, 755)
t0, b0 = body(block5)
tall = longb
while body(tall)[1] - body(tall)[0] < (b0 - t0) - 1:
    tall = rowadd(tall, int(min(110, (b0 - t0) - (body(tall)[1] - body(tall)[0]))))
A_top, A_bot = boxes['AL'][2], boxes['AL'][3]
S = (A_bot - A_top) / (body(tall)[1] - body(tall)[0])   # one scale -> same leaf size everywhere
print('scale %.3f' % S, 'tall body', body(tall)[1] - body(tall)[0], 'source widths', tall.shape[1], longb.shape[1])


def make(src, x0, x1, top, bot):
    """scale a source window to fill map x0..x1 with its median top/bottom on top/bot.
    returns (sprite, X, Y) with 16 px padding rows"""
    spr = resize(src, x1 - x0, src.shape[0] * S)
    tt, bb = body(spr)
    f = (bot - top) / (bb - tt)
    if abs(f - 1) > 0.005:
        spr = resize(src, x1 - x0, src.shape[0] * S * f)
        tt, bb = body(spr)
    pad = 16
    spr = np.concatenate([np.zeros((pad, spr.shape[1], 4)), spr, np.zeros((pad, spr.shape[1], 4))], 0)
    return spr, x0, int(round(top - tt)) - pad


def smooth(s):
    s = np.clip(s, 0, 1)
    return s * s * (3 - 2 * s)


def bend(spr, X, Y, wt_top, top_t, wt_bot, bot_t):
    """per column, move the silhouette top toward top_t and bottom toward bot_t
    (map coords) by the given weights (arrays over the sprite's columns)"""
    h, w, _ = spr.shape
    a = spr[..., 3] > 0.5
    ys = np.arange(h, dtype=float)
    out = spr.copy()
    for x in range(w):
        if wt_top[x] <= 0 and wt_bot[x] <= 0:
            continue
        c = np.where(a[:, x])[0]
        if len(c) == 0:
            continue
        t, b = float(c.min()), float(c.max())
        tn = t + ((top_t - Y) - t) * wt_top[x]
        bn = b + ((bot_t - Y) - b) * wt_bot[x]
        srcy = t + (ys - tn) * (b - t) / max(bn - tn, 1e-3)
        for ch in range(4):
            out[:, x, ch] = np.interp(srcy, ys, spr[:, x, ch], left=0, right=0)
    return out


def ramp(w, at_left, at_right):
    """weights 1 at a junction end, 0 further than ZONE px from it"""
    xs = np.arange(w, dtype=float)
    wt = np.zeros(w)
    if at_left:
        wt = np.maximum(wt, smooth(1 - xs / ZONE))
    if at_right:
        wt = np.maximum(wt, smooth(1 - (w - 1 - xs) / ZONE))
    return wt


placed = []
for row, flip, off in (('A', False, 140), ('B', True, 300)):
    xl0, xl1, top, bot = boxes[row + 'L']
    xr0, xr1, _, _ = boxes[row + 'R']
    # middle bush: from the left box's right edge to the right box's left edge
    x0, x1 = xl1 - TUCK, xr0 + TUCK
    wsrc = int(round((x1 - x0) / S))
    win = tall[:, off:off + wsrc]
    if flip:
        win = win[:, ::-1]
    spr, X, Y = make(win, x0, x1, top, bot)
    wt = ramp(spr.shape[1], True, True)
    spr = bend(spr, X, Y, wt, top, wt, bot)
    placed.append((spr, X, Y))
    # side bushes: free leafy outer end, straight inner end against the box
    sx0, sx1 = 106, xl0 + TUCK
    wsrc = int(round((sx1 - sx0) / S))
    side = tall[:, :wsrc] if row == 'A' else tall[:, -wsrc:][:, ::-1]   # natural end on the left
    spr, X, Y = make(side, sx0, sx1, top, bot)
    wt = ramp(spr.shape[1], False, True)
    spr = bend(spr, X, Y, wt, top, wt, bot)
    placed.append((spr, X, Y))
    # mirror for the right box: straight end TUCK px under the right box's right outline
    placed.append((spr[:, ::-1], xr1 - TUCK + 1, Y))

# bottom row, two ways (env MODE):
#  front    - keep the L walls; the bottom bush (between the legs) is drawn IN FRONT of the
#             L's top part, so the box no longer lies on top of it (the box is behind it)
#  straight - the L walls become straight 2-tile walls like the other boxes and the bottom
#             bush is as tall as them, edge to edge, like the rows above
import os
MODE = os.environ.get('MODE', 'front')
LL, LR = boxes['LL'], boxes['LR']
front = []          # drawn after the boxes
leg_cols = None
if MODE == 'front':
    # RAISE: px the bush's top edge rises over the L's top part (covering its dark bottom strip)
    RAISE = int(os.environ.get('RAISE', '0'))
    top = max(LL['arm_bot'], LR['arm_bot']) - RAISE
    bot = max(LL['leg_bot'], LR['leg_bot'])
    x0, x1 = LL['leg_in'] - TUCK, LR['leg_in'] + TUCK
    lb = longb
    D = int(round((body(lb)[1] - body(lb)[0]) - (bot - top) / S))
    if D > 0:
        lb = rowcut(lb, D)
    wsrc = int(round((x1 - x0) / S))
    wide_lb = widen(lb, wsrc + 400)
    c0 = (wide_lb.shape[1] - wsrc) // 2
    spr, X, Y = make(wide_lb[:, c0:c0 + wsrc], x0, x1, top, bot)
    wt = ramp(spr.shape[1], True, True)
    spr = bend(spr, X, Y, wt, top, wt, bot)       # meets each leg exactly in the L's corner
    front.append((spr, X, Y))
    leg_cols = (LL['leg_in'], LR['leg_in'])       # legs are redrawn over the bush's cut ends
else:
    # replace each L wall by a copy of a standing 2-tile box at the L's outer edge
    keep = []
    for c in crates:
        x0_, x1_, y0_, y1_ = bbox(c['mask'])
        if 880 < y0_ < 910:
            continue
        keep.append(c)
    def box_copy(src_key, left=None, right=None, top_y=None):
        bx0, bx1, by0, by1 = boxes[src_key]
        src = [c for c in crates if bbox(c['mask']) == (bx0, bx1, by0, by1)][0]['lay']
        piece = src[by0:by1 + 1, bx0:bx1 + 1]
        lay = np.zeros((H, W, 4))
        nx = left if left is not None else right - (bx1 - bx0)
        lay[top_y:top_y + piece.shape[0], nx:nx + piece.shape[1]] = piece
        return dict(lay=lay, mask=lay[..., 3] > 0.5)
    l_left = 113
    r_right = 654
    keep.append(box_copy('AL', left=l_left, top_y=LL['top']))
    keep.append(box_copy('AR', right=r_right, top_y=LR['top']))
    crates = keep
    bl = bbox(crates[-2]['mask']); br = bbox(crates[-1]['mask'])
    print('new bottom boxes', bl, br)
    top, bot = bl[2], bl[3]
    x0, x1 = bl[1] - TUCK, br[0] + TUCK
    wsrc = int(round((x1 - x0) / S))
    wide_t = widen(tall, wsrc + 400)
    c0 = (wide_t.shape[1] - wsrc) // 2
    spr, X, Y = make(wide_t[:, c0:c0 + wsrc], x0, x1, top, bot)
    wt = ramp(spr.shape[1], True, True)
    spr = bend(spr, X, Y, wt, top, wt, bot)
    placed.append((spr, X, Y))

# ---------------- floor: cartoon dirt + faint tiles
dirt = np.asarray(Image.open(DIRT).convert('RGB')).astype(float)
dirt = np.array([216.0, 184.0, 144.0]) + (dirt - dirt.reshape(-1, 3).mean(0)) * 0.9
cc = np.floor((np.arange(W) - CX0) / CW).astype(int)
rr = np.floor((np.arange(H) - RY0) / RH).astype(int)
par = ((rr[:, None] + cc[None, :]) % 2)[..., None]
canvas = dirt * np.where(par == 0, 1.0, 0.965)
# death marks painted on the floor, under the bushes and boxes (env MARKS = json list)
import json as _json
for _m in _json.loads(os.environ.get('MARKS', '[]')):
    _img = Image.open(_m['file']).convert('RGBA')
    _s = _m.get('scale', 0.36)
    _img = _img.resize((max(1, int(_img.width * _s)), max(1, int(_img.height * _s))), Image.LANCZOS)
    if _m.get('flip'):
        _img = _img.transpose(Image.FLIP_LEFT_RIGHT)
    if _m.get('rot'):
        _img = _img.rotate(_m['rot'], resample=Image.BICUBIC, expand=True)
    _a = np.asarray(_img).astype(float)
    _x0, _y0 = int(_m['x'] - _img.width / 2), int(_m['y'] - _img.height / 2)
    _pm = np.dstack([_a[..., :3] * (_a[..., 3:] / 255.0), _a[..., 3:] / 255.0])
    _h, _w = _pm.shape[:2]
    _X0, _Y0 = max(0, _x0), max(0, _y0)
    _X1, _Y1 = min(W, _x0 + _w), min(H, _y0 + _h)
    _s2 = _pm[_Y0 - _y0:_Y1 - _y0, _X0 - _x0:_X1 - _x0]
    canvas[_Y0:_Y1, _X0:_X1] = _s2[..., :3] + canvas[_Y0:_Y1, _X0:_X1] * (1 - _s2[..., 3:4])


def over(canvas, pm, x, y):
    h, w = pm.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + w), min(H, y + h)
    s = pm[y0 - y:y1 - y, x0 - x:x1 - x]
    canvas[y0:y1, x0:x1] = s[..., :3] + canvas[y0:y1, x0:x1] * (1 - s[..., 3:4])


for pm, x, y in placed:
    over(canvas, pm, int(x), int(y))
for c in crates:
    canvas = c['lay'][..., :3] + canvas * (1 - c['lay'][..., 3:4])
for pm, x, y in front:
    over(canvas, pm, int(x), int(y))
if leg_cols is not None:
    # redraw the L walls' legs (and corner) on top so the bush's cut ends stay hidden
    colmask = np.zeros((1, W, 1))
    colmask[0, :leg_cols[0] + 1] = 1
    colmask[0, leg_cols[1]:] = 1
    for c in crates:
        x0_, x1_, y0_, y1_ = bbox(c['mask'])
        if 880 < y0_ < 910:
            lay = c['lay'] * colmask
            canvas = lay[..., :3] + canvas * (1 - lay[..., 3:4])
out = Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8))
out.save(OUT)
print('saved', OUT)
