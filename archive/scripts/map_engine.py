"""Map engine: a tile grid (text, one line per row: '#' box, 'g' bush, '.' floor) -> the finished map
in the approved style, built only from the approved pieces.
  Boxes:  a run of '#' inside one row = a box wall that long (1 = a single box);
          a column of two '#' = a standing 2-tile box.
  Bushes: every 'g' rectangle = one trimmed hedge cut from the one Gemini hedge drawing. An end that
          touches a box is cut straight, tucked 3 px under the box outline and bent onto the box's
          corners (same height as the box); a free end keeps its natural leafy end.
  Water:  'w' = one water block; touching blocks join into one body of water (map_water.py).
  Bridge: 'b' = water with a wooden bridge over it (map_bridge.py); the bridge reaches onto both banks.
  Hole:   'h' = ant hole (map_hole.py), a teleport for ants; which holes are linked is game data, not art.
  Objects (art in <out folder>/objects/): 'l' hollow log, 'm' bouncy mushroom,
          'r' tall boulder, 'o' round rock, 's' sugar pile. Each rectangle of a code = one object, fitted
          into its tiles and standing on their bottom edge; objects right of the centre are mirrored.
  Depth: ponds first, then every bush, box and object by its bottom edge (lower = in front).
Tiles are 59.55 x 59.6 px like the approved map, so boxes and leaves keep their approved size per tile;
the canvas grows with the grid (18 x 32 tiles -> 1072 x 1908 px, about a 1080 x 1920 phone screen).
usage: map_engine.py layout.txt out.png"""
import os
import sys
import json
sys.path.insert(0, '/home/claude/scripts')
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
import map_kit as K
from map_water import render_water
from map_bridge import draw_bridge, shadow as bridge_shadow
from map_hole import draw_hole

CW, RH, S, TUCK = K.CW, K.RH, K.S, K.TUCK
OX, OY = K.CX0, K.RY0                      # grid origin of the approved map (where the pieces come from)
FREE = 3                                   # px a free leafy end reaches past its tile edge


def old_tx(c):
    return OX + c * CW


def old_ty(r):
    return OY + r * RH


# ---------------- box pieces (premultiplied RGBA) from the approved 3-box walls and standing boxes
L0, L1 = K.crates[0]['lay'], K.crates[1]['lay']
_ys = np.where((L0[..., 3] > 0.01).any(1) | (L1[..., 3] > 0.01).any(1))[0]
WY0, WY1 = _ys.min(), _ys.max() + 1
LEFT_END = L1[WY0:WY1, 591:653]            # outline, frame and the first compartment
MIDS = [L1[WY0:WY1, 653:711], L0[WY0:WY1, 56:115]]   # divider + compartment (two different drawings)
RIGHT_END = L0[WY0:WY1, 115:178]           # divider, last compartment, frame and outline
WALL_ANCHOR = (591 - old_tx(10), WY0 - old_ty(3))


def squeeze(pm, w):
    return K.resize(pm, w, pm.shape[0])


def hwall(n):
    if n == 1:
        inner = int(round(CW + 3 - 15 - 15))
        return np.concatenate([L1[WY0:WY1, 591:606], squeeze(L1[WY0:WY1, 606:653], inner), L0[WY0:WY1, 163:178]], 1)
    return np.concatenate([LEFT_END] + [MIDS[i % 2] for i in range(n - 2)] + [RIGHT_END], 1)


def stand_piece(i):
    lay = K.crates[i]['lay']
    ys, xs = np.where(lay[..., 3] > 0.01)
    piece = lay[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    x0, x1, y0, y1 = K.bbox(K.crates[i]['mask'])
    col = int(round((x0 + 1.5 - OX) / CW))
    row = int(round((y0 + 2 - OY) / RH))
    return piece, (xs.min() - old_tx(col), ys.min() - old_ty(row))


STAND = {'L': stand_piece(2), 'R': stand_piece(3)}    # both drawn with 2 compartments

# ---------------- hedge sources
TALL = K.tall
TALL_R = TALL[:, ::-1]


def narrow(src, wsrc, ov=40, at=0.5):
    """cut a hedge down to wsrc source px keeping BOTH natural leafy ends"""
    if src.shape[1] <= wsrc:
        return K.widen(src, wsrc)
    half = int(wsrc * at)
    left = src[:, :half + ov // 2]
    right = src[:, src.shape[1] - (wsrc - half) - ov // 2:]
    return K.join(left, right, ov)


def build(rows, out):
    grid = np.array([list(r) for r in rows])
    R, C = grid.shape
    W, H = int(round(C * CW)), int(round(R * RH))
    NX, NY = (W - C * CW) / 2, (H - R * RH) / 2

    def tx(c):
        return NX + c * CW

    def ty(r):
        return NY + r * RH

    # ---- boxes
    boxes, cell_box = [], {}
    lab, n = ndi.label(grid == '#')
    for i in range(1, n + 1):
        rr, cc = np.where(lab == i)
        r0, r1, c0, c1 = rr.min(), rr.max(), cc.min(), cc.max()
        if r0 == r1:
            piece, anc = hwall(c1 - c0 + 1), WALL_ANCHOR
        elif c0 == c1 and r1 - r0 == 1:
            piece, anc = STAND['L' if c0 < C / 2 else 'R']
        else:
            raise ValueError(f'box shape not supported at rows {r0}-{r1} cols {c0}-{c1}')
        x, y = int(round(tx(c0) + anc[0])), int(round(ty(r0) + anc[1]))
        boxes.append((piece, x, y, int(r1)))
        a = piece[..., 3] > 0.5
        ys_, xs_ = np.where(a)
        bb = (x + xs_.min(), x + xs_.max(), y + ys_.min(), y + ys_.max())
        for r_, c_ in zip(rr, cc):
            cell_box[(int(r_), int(c_))] = bb

    # ---- bushes
    bushes = []
    lab, n = ndi.label(grid == 'g')
    rects = []
    for i in range(1, n + 1):
        rr, cc = np.where(lab == i)
        r0, r1, c0, c1 = rr.min(), rr.max(), cc.min(), cc.max()
        if len(rr) != (r1 - r0 + 1) * (c1 - c0 + 1):
            raise ValueError(f'bush at rows {r0}-{r1} cols {c0}-{c1} is not a rectangle')
        rects.append((int(r0), int(r1), int(c0), int(c1)))
    made = {}
    k = 0
    for r0, r1, c0, c1 in sorted(rects, key=lambda t: (t[0], t[2])):
        mirror = (r0, r1, C - 1 - c1, C - 1 - c0)
        if mirror in made and mirror != (r0, r1, c0, c1):          # right half: mirror of the left bush
            spr, X, Y, w = made[mirror]
            Xm = int(round(W - (X + spr.shape[1])))
            bushes.append((spr[:, ::-1], Xm, Y, r1))
            continue
        lb = all(grid[r, c0 - 1] == '#' for r in range(r0, r1 + 1)) if c0 > 0 else False
        rb = all(grid[r, c1 + 1] == '#' for r in range(r0, r1 + 1)) if c1 < C - 1 else False
        if lb:
            bl = cell_box[(r0, c0 - 1)]
            x0, top, bot = bl[1] - TUCK, bl[2], bl[3]
        else:
            x0 = tx(c0) - FREE
        if rb:
            br = cell_box[(r0, c1 + 1)]
            x1, top, bot = br[0] + TUCK, br[2], br[3]
        else:
            x1 = tx(c1 + 1) + FREE
        if not (lb or rb):
            top, bot = (ty(r0) - 2, ty(r1 + 1)) if r1 > r0 else (ty(r0) - 1, ty(r0 + 1) + 1)
        src_t = TALL
        if r1 == r0:                                               # 1-tall hedge: fewer rows
            src_t = K.longb
            D = int(round((K.body(src_t)[1] - K.body(src_t)[0]) - (bot - top) / S))
            if D > 0:
                src_t = K.rowcut(src_t, D)
        wsrc = int(round((x1 - x0) / S))
        flip = k % 2 == 1
        src = src_t[:, ::-1] if flip else src_t
        if not lb and not rb:
            piece = narrow(src, wsrc, at=(0.42, 0.58, 0.5, 0.36, 0.64)[k % 5])
        elif not lb and rb:
            piece = src[:, :wsrc]                                  # natural left end
        elif lb and not rb:
            piece = src[:, -wsrc:]                                 # natural right end
        else:
            wide = src if src.shape[1] >= wsrc + 240 else K.widen(src, wsrc + 240)
            off = (wide.shape[1] - wsrc) // 2
            piece = wide[:, off:off + wsrc]                        # straight cut at both ends
        k += 1
        spr, X, Y = K.make(piece, x0, x1, top, bot)
        if lb or rb:
            wt = K.ramp(spr.shape[1], lb, rb)
            spr = K.bend(spr, X, Y, wt, top, wt, bot)
        X = int(round(X))
        bushes.append((spr, X, Y, r1))
        made[(r0, r1, c0, c1)] = (spr, X, Y, x1 - x0)

    # ---- objects
    OBJ = {'l': ('log', 'stand'), 'm': ('mushroom', 'stand'), 'r': ('boulder', 'stand'),
           'o': ('rock', 'stand'), 's': ('sugar', 'stand')}
    objdir = os.path.join(os.path.dirname(os.path.abspath(out)), 'objects')
    MULT = {'mushroom': 1.22, 'sugar': 1.5}                     # drawn a bit bigger than their tiles
    flats, stands = [], []
    for code, (name, mode) in OBJ.items():
        lab, n = ndi.label(grid == code)
        if n == 0:
            continue
        img = np.asarray(Image.open(os.path.join(objdir, name + '.png')).convert('RGBA')).astype(float)
        pm0 = np.dstack([img[..., :3] * img[..., 3:] / 255.0, img[..., 3:] / 255.0])
        for i in range(1, n + 1):
            rr, cc = np.where(lab == i)
            r0, r1, c0, c1 = rr.min(), rr.max(), cc.min(), cc.max()
            if len(rr) != (r1 - r0 + 1) * (c1 - c0 + 1):
                raise ValueError(f'{name} at rows {r0}-{r1} cols {c0}-{c1} is not a rectangle')
            bw, bh = (c1 - c0 + 1) * CW, (r1 - r0 + 1) * RH
            ih, iw = pm0.shape[:2]
            if mode == 'flat':                                     # pond: fill the width, stretch a little in height
                sx = bw * 1.02 / iw
                sy = min(bh * 0.96 / ih, sx * 1.15)
                w, h = int(round(iw * sx)), int(round(ih * sy))
            else:
                sc = min(bw * 0.98 / iw, bh * 0.98 / ih) * MULT.get(name, 1.0)
                w, h = int(round(iw * sc)), int(round(ih * sc))
            pm = K.resize(pm0, w, h)
            cx = tx(c0) + bw / 2
            if cx > W / 2 + 1:
                pm = pm[:, ::-1]                                   # mirrored on the right side
            x = int(round(cx - w / 2))
            if mode == 'flat':
                y = int(round(ty(r0) + (bh - h) / 2))
                flats.append((pm, x, y))
            else:
                y = int(round(ty(r1 + 1) - h - 1))
                stands.append((int(r1), 2, pm, x, y))

    # ---- floor: the approved cartoon dirt (stretched to the canvas) + a faint tile checker
    dirt = Image.open(K.DIRT).convert('RGB')
    f_ = max(W / dirt.width, H / dirt.height)                     # scale to cover, then crop (never squash)
    dirt = dirt.resize((int(np.ceil(dirt.width * f_)), int(np.ceil(dirt.height * f_))), Image.LANCZOS)
    ox_, oy_ = (dirt.width - W) // 2, (dirt.height - H) // 2
    dirt = dirt.crop((ox_, oy_, ox_ + W, oy_ + H))
    dirt = np.asarray(dirt).astype(float)
    dirt = np.array([216.0, 184.0, 144.0]) + (dirt - dirt.reshape(-1, 3).mean(0)) * 0.9
    cc_ = np.floor((np.arange(W) - NX) / CW).astype(int)
    rr_ = np.floor((np.arange(H) - NY) / RH).astype(int)
    par = ((rr_[:, None] + cc_[None, :]) % 2)[..., None]
    canvas = dirt * np.where(par == 0, 1.0, 0.965)

    def over(pm, x, y):
        h, w = pm.shape[:2]
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(W, x + w), min(H, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        s = pm[y0 - y:y1 - y, x0 - x:x1 - x]
        canvas[y0:y1, x0:x1] = s[..., :3] + canvas[y0:y1, x0:x1] * (1 - s[..., 3:4])

    water = render_water(grid, W, H, tx, ty)
    if water is not None:
        canvas = water[..., :3] + canvas * (1 - water[..., 3:4])
    lab_b, nb = ndi.label(grid == 'b')
    for i in range(1, nb + 1):
        rr, cc = np.where(lab_b == i)
        r0, r1, c0, c1 = rr.min(), rr.max(), cc.min(), cc.max()
        bx0, bx1 = tx(c0) + 3, tx(c1 + 1) - 3
        by0, by1 = ty(r0) - 14, ty(r1 + 1) + 11
        sh = bridge_shadow(bx1 - bx0, by1 - by0 - 14)
        over(sh, int(round(bx0 - 5)), int(round(by0 + 14)))
        over(draw_bridge(bx1 - bx0, by1 - by0, seed=int(r0 * 31 + c0)), int(round(bx0)), int(round(by0)))
    lab_h, nh = ndi.label(grid == 'h')
    for i in range(1, nh + 1):
        rr, cc = np.where(lab_h == i)
        hw, hh = CW * 1.8, RH * 1.42
        cx_, cy_ = tx(cc.mean() + 0.5), ty(rr.mean()) + RH * 0.50
        over(draw_hole(hw, hh, seed=int(rr[0] * 17 + cc[0])), int(round(cx_ - hw / 2)), int(round(cy_ - hh * 0.54)))
    for pm, x, y in flats:
        over(pm, x, y)
    order = [(r1_, 0, spr, int(X), int(Y)) for spr, X, Y, r1_ in bushes]      # same bottom row: bush, then box,
    order += [(r1_, 1, piece, x, y) for piece, x, y, r1_ in boxes]            # then object

    order += stands
    for _, _, pm, x, y in sorted(order, key=lambda t: (t[0], t[1])):
        over(pm, x, y)
    Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8)).save(out)
    meta = dict(cols=C, rows=R, width=W, height=H, tile_w=CW, tile_h=RH, origin=[NX, NY])
    json.dump(meta, open(out.replace('.png', '_grid.json'), 'w'))
    print('saved', out, (W, H), len(boxes), 'boxes', len(bushes), 'bushes', len(flats) + len(stands), 'objects')


if __name__ == '__main__':
    rows = [r.strip() for r in open(sys.argv[1]).read().split('\n') if r.strip()]
    build(rows, sys.argv[2])
