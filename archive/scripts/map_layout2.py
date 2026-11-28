"""Layout 2 "Three Gates": a planned, mirrored 13 x 23 map built only from the approved pieces
(the two 3-box walls, the four standing boxes and the one hedge drawing) on the dirt floor.

Bands from the top (rows are 0-based):
  r0-1   escape line, the ants come in here
  r2     GATE WALL: corner box, side gate (2 wide), 3-box wall, centre gate (1 wide),
         3-box wall, side gate (2 wide), corner box
  r4-5   GATE BUSHES: 2x2 bush in front of each side gate
  r5     CENTRE SHIELD: 3-box wall right below the centre gate
  r7-8   SIDE BUNKERS: 2x2 bush hidden behind a standing box
  r10-11 HIDEOUT: 3x2 bush in the dead centre
  r13-14 LOW POCKETS: free 2x2 bushes on both sides
  r16-17 LAUNCH FENCE: bush + standing box, gap, 3x2 bush, gap, standing box + bush
  r19-22 START ZONE
usage: map_layout2.py out.png"""
import sys
sys.path.insert(0, '/home/claude/scripts')
import numpy as np
from PIL import Image
import map_kit as K

OUT = sys.argv[1]
W, H = K.W, K.H
CX0, CW, RY0, RH = K.CX0, K.CW, K.RY0, K.RH
TUCK = K.TUCK
S = K.S
INSET = -3                      # px a free bush's leafy end keeps from its tile edge (<0: leaf tips poke out a little)


def tx(c):
    return CX0 + c * CW


def ty(r):
    return RY0 + r * RH


LAYOUT = [
    ".............",   # 0  escape line
    ".............",   # 1
    "#..###.###..#",   # 2  gate wall
    ".............",   # 3
    ".gg.......gg.",   # 4  gate bushes (2x2)
    ".gg..###..gg.",   # 5  centre shield
    ".............",   # 6
    ".gg#.....#gg.",   # 7  side bunkers
    ".gg#.....#gg.",   # 8
    ".............",   # 9
    ".....ggg.....",   # 10 hideout
    ".....ggg.....",   # 11
    ".............",   # 12
    ".gg.......gg.",   # 13 low pockets
    ".gg.......gg.",   # 14
    ".............",   # 15
    ".gg#.ggg.#gg.",   # 16 launch fence
    ".gg#.ggg.#gg.",   # 17
    ".............",   # 18
    ".............",   # 19 start zone
    ".............",   # 20
    ".............",   # 21
    ".............",   # 22
]


# ---------------- box pieces from the approved boxes (premultiplied RGBA)
def layer(i):
    return K.crates[i]['lay']


def rows_of(*idx):
    ys = np.where(np.any([layer(i)[..., 3] > 0.01 for i in idx], 0).any(1))[0]
    return ys.min(), ys.max() + 1


L0, L1 = layer(0), layer(1)                      # 3-box walls, row 3: cols 0-2 and cols 10-12
wy0, wy1 = rows_of(0, 1)


def squeeze(pm, w):
    return K.resize(pm, w, pm.shape[0])


# full 3-box wall: left end of the right wall (its outline is whole) + right end of the left wall
wall3 = np.concatenate([L1[wy0:wy1, 591:711], L0[wy0:wy1, 115:178]], 1)
wall3_anchor = (591 - tx(10), wy0 - ty(3))
# single boxes for the two corners (touch the screen edge like the approved walls did)
single_l = np.concatenate([L0[wy0:wy1, 0:9], squeeze(L0[wy0:wy1, 9:56], 34), L0[wy0:wy1, 163:178]], 1)
single_r = np.concatenate([L1[wy0:wy1, 591:606], squeeze(L1[wy0:wy1, 713:759], 33), L1[wy0:wy1, 759:768]], 1)


def stand(i):
    lay = layer(i)
    a = lay[..., 3] > 0.01
    ys, xs = np.where(a)
    piece = lay[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    x0, x1, y0, y1 = K.bbox(K.crates[i]['mask'])
    col = int(round((x0 + 1.5 - CX0) / CW))
    row = int(round((y0 + 2 - RY0) / RH))
    return piece, (xs.min() - tx(col), ys.min() - ty(row))


boxes = []                                       # (piece, x, y)


def put_box(piece, anchor, c, r):
    boxes.append((piece, int(round(tx(c) + anchor[0])), int(round(ty(r) + anchor[1]))))


put_box(single_l, (0 - tx(0), wy0 - ty(3)), 0, 2)
put_box(wall3, wall3_anchor, 3, 2)
put_box(wall3, wall3_anchor, 7, 2)
boxes.append((single_r, 710, int(round(ty(2) + wy0 - ty(3)))))
put_box(wall3, wall3_anchor, 5, 5)
for i, c, r in ((2, 3, 7), (3, 9, 7), (2, 3, 16), (3, 9, 16)):   # 2-compartment boxes everywhere
    p, anc = stand(i)
    put_box(p, anc, c, r)


def box_px(c, r):
    """outline x0, x1, y0, y1 of the box placed with its tile at (c, r)"""
    for piece, x, y in boxes:
        a = piece[..., 3] > 0.5
        ys, xs = np.where(a)
        bx0, bx1, by0, by1 = x + xs.min(), x + xs.max(), y + ys.min(), y + ys.max()
        if bx0 - 3 <= tx(c) + CW / 2 <= bx1 + 3 and by0 - 3 <= ty(r) + RH / 2 <= by1 + 3:
            return bx0, bx1, by0, by1
    raise KeyError((c, r))


# ---------------- hedges (one Gemini drawing, same leaf size everywhere)
def narrow(src, wsrc, ov=40, at=0.5):
    """cut a hedge down to wsrc source px, keeping BOTH of its natural leafy ends"""
    if src.shape[1] <= wsrc:
        return src
    half = int(wsrc * at)
    left = src[:, :half + ov // 2]
    right = src[:, src.shape[1] - (wsrc - half) - ov // 2:]
    return K.join(left, right, ov)


def two_tall(top_bot_rows):
    r0, r1 = top_bot_rows
    return ty(r0) - 2, ty(r1 + 1)


bushes = []                                      # (sprite, X, Y)


def free_bush(src, c0, c1, r0, r1, at=0.5, flip=False):
    x0, x1 = tx(c0) + INSET, tx(c1 + 1) - INSET
    if r1 > r0:
        top, bot = two_tall((r0, r1))
    else:
        top, bot = ty(r0) - 1, ty(r0 + 1) + 1
    wsrc = int(round((x1 - x0) / S))
    piece = narrow(src, wsrc, at=at)
    if flip:
        piece = piece[:, ::-1]
    spr, X, Y = K.make(piece, x0, x1, top, bot)
    return spr, X, Y


def box_bush_left(src_end, c0, box_c, r0, r1):
    """bush from column c0 up to the box at box_c (to its right): leafy left end, straight
    right end tucked under the box outline and bent onto the box's corners"""
    bx0, bx1, by0, by1 = box_px(box_c, r0)
    x0, x1 = tx(c0) + 2, bx0 + TUCK
    wsrc = int(round((x1 - x0) / S))
    piece = src_end[:, :wsrc]
    spr, X, Y = K.make(piece, x0, x1, by0, by1)
    wt = K.ramp(spr.shape[1], False, True)
    spr = K.bend(spr, X, Y, wt, by0, wt, by1)
    return spr, X, Y, (bx0, bx1)


tall = K.tall
tall_r = tall[:, ::-1]                           # natural right end turned into a left end
block5 = K.block5

# side bunkers r7-8 and launch fence sides r16-17 (mirrored on the right)
for src_end, r in ((tall, 7), (tall_r, 16)):
    spr, X, Y, (bx0, bx1) = box_bush_left(src_end, 1, 3, r, r + 1)
    bushes.append((spr, X, Y))
    rb = box_px(9, r)
    bushes.append((spr[:, ::-1], rb[1] - TUCK + 1 - 0, Y))
# every free bush: the same trimmed hedge, cut down with both natural leafy ends kept
bushes.append(free_bush(tall_r, 5, 7, 10, 11, at=0.60))          # hideout
bushes.append(free_bush(tall, 5, 7, 16, 17, at=0.55))            # launch centre
for src, r, at in ((tall, 4, 0.40), (tall_r, 13, 0.60)):          # gate bushes, low pockets
    spr, X, Y = free_bush(src, 1, 2, r, r + 1, at=at)
    bushes.append((spr, X, Y))
    xr = int(round(tx(13) - (X - tx(0)) - spr.shape[1]))         # mirror into columns 10-11
    bushes.append((spr[:, ::-1], xr, Y))

# ---------------- floor: cartoon dirt + faint tiles (same as the approved map)
dirt = np.asarray(Image.open(K.DIRT).convert('RGB')).astype(float)
dirt = np.array([216.0, 184.0, 144.0]) + (dirt - dirt.reshape(-1, 3).mean(0)) * 0.9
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


for spr, X, Y in bushes:
    over(canvas, spr, int(X), int(Y))
for piece, x, y in boxes:
    over(canvas, piece, x, y)
Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8)).save(OUT)
np.save(OUT.replace('.png', '_layout.npy'), np.array([list(r) for r in LAYOUT]))
print('saved', OUT)
