"""Boss animations from Gemini pose sheets (Nov 30): Artem wanted the bosses to "use their hands, head and everything".

Gemini drew each approved boss again in 8 poses (2 rows x 4, facing right, no text):
  1-4  the walk: one leg lifted, that foot stamped down, the other leg lifted, that foot stamped down
  5    wind up (arms or weapon pulled back)      6  the strike (fists, spear, jaws)
  7    the head attack (headbutt, bite)           8  the roar
The poses are cut out, scaled to the approved picture's pixel size (same on_screen factor as before), lined up on the
floor and on the legs, and put on one canvas, so every strip of a boss has the same frame size and anchor:

  walk     8 frames, loop, poses 1 1 2 2 3 3 4 4: the body rises on the lifted leg and squashes on the stamp
           (stomp_frames: shake the screen and puff dust there)
  attack   8 frames: wind up, the strike lands on frame 4 (like every other bite strip)
  attack2  8 frames: crouch, the head attack lands on frame 4 (the game plays attack and attack2 in turn)
  roar     8 frames, loop: the roar pose shaking (when it walks in, and when it is hurt badly)
  death    2 versions from the approved picture, as before (new_enemy_anim.death)

usage: python3 boss_pose_anim.py [boss ...]   (default: every boss that has a pose sheet)
Writes squished_assets/anim_export/bosses/ (the strips and bosses.json; bosses without a pose sheet keep the strips
made by new_enemy_anim.py) and a preview sheet squished_assets/anim_export/bosses/boss_poses_preview.png.
"""
import json
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from scipy.signal import fftconvolve

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import new_enemy_anim as NA                                    # noqa: E402  (death strips, saving, the boss table)

E = '/home/claude/squished_assets/enemies/boss/'
SHEETS = E + 'poses/gemini/gemini_{}_poses.png'
POSES = E + 'poses/'
OUT = '/home/claude/squished_assets/anim_export/bosses/'
NF = 8
OUTLINE = np.array([26, 26, 26], np.float32)
FPS = dict(walk=7, attack=10, attack2=10, roar=12)
# a pose Gemini drew off-model is replaced by another of the same sheet (0-based pose numbers)
# the mandible's ram pose (7) lost its glowing red eye: its head attack uses the snap pose (6) instead
SWAP = {'boss_mandible': {6: 5}}


def cut_poses(path):
    """the 8 poses of a sheet in reading order, as RGBA arrays (white background and holes see-through)"""
    a = np.asarray(Image.open(path).convert('RGB')).astype(np.float32)
    H, W, _ = a.shape
    mn = a.min(-1)
    white = mn >= 236
    lw, _ = ndi.label(white)
    border = set(np.unique(np.concatenate([lw[0], lw[-1], lw[:, 0], lw[:, -1]]))) - {0}
    bg = np.isin(lw, list(border))
    obj = ~bg
    lo, no = ndi.label(obj)
    sizes = ndi.sum(obj, lo, range(1, no + 1))
    obj &= np.isin(lo, 1 + np.where(sizes >= 300)[0])          # stamp lines and specks of noise go
    for g in (3, 2, 4, 6, 8, 1, 10, 13, 16):
        groups, _ = ndi.label(ndi.binary_dilation(obj, iterations=g))
        items = []
        for gi, sl in enumerate(ndi.find_objects(groups), 1):
            m = obj & (groups == gi)
            if m.sum() >= 2500:
                items.append((sl, m))
        if len(items) == 8:
            break
    else:
        raise SystemExit(f'{path}: could not find 8 poses (got {len(items)})')
    items.sort(key=lambda it: ((it[0][0].start + it[0][0].stop) / 2 > H / 2, it[0][1].start))
    poses = []
    for sl, m in items:
        ys, xs = np.nonzero(m)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        mm = m[y0:y1, x0:x1].copy()
        rgb = a[y0:y1, x0:x1].copy()
        # big white holes inside (between an arm and the body) are background too; eyes and teeth stay
        hw = (rgb.min(-1) >= 236) & mm
        lh, nh = ndi.label(hw)
        if nh:
            hs = ndi.sum(hw, lh, range(1, nh + 1))
            mm &= ~np.isin(lh, 1 + np.where(hs >= 400)[0])
        # un-blend the soft edge: a pixel next to the background is the outline mixed with white
        edge = mm & ndi.binary_dilation(~mm, iterations=2)
        lum = rgb.mean(-1)
        al = np.where(mm, 1.0, 0.0).astype(np.float32)
        ea = np.clip((255.0 - lum) / (255.0 - 26.0), 0, 1)
        al[edge] = ea[edge]
        rgb[edge] = OUTLINE
        poses.append(np.dstack([rgb / 255.0, al]).astype(np.float32))
    return poses


def resize(p, s):
    """scale a pose by s; the result is premultiplied (like new_enemy_anim.load), so edges stay clean"""
    import cv2
    pm = p.copy()
    pm[..., :3] *= pm[..., 3:4]
    h, w = p.shape[:2]
    nw, nh = max(1, round(w * s)), max(1, round(h * s))
    r = cv2.resize(pm, (nw, nh), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    return np.clip(r, 0, 1)


def align(poses, s):
    """scale every pose by s, then line the poses up: the feet on one row, the legs over one point"""
    sc = [resize(p, s) for p in poses]
    w8 = []
    for p in sc:
        m = p[..., 3] > 0.3
        h = m.shape[0]
        wts = np.linspace(0.25, 1.0, h)[:, None]                  # the lower body counts most
        w8.append(m * wts)
    ref = w8[0]
    rh, rw = ref.shape
    feet = [int(np.nonzero((p[..., 3] > 0.3).any(1))[0].max()) for p in sc]
    offs = [0]
    for k in range(1, len(sc)):                                   # slide pose k under the first pose, feet on one row
        m = w8[k]
        h, w = m.shape
        d = feet[0] - feet[k]                                     # pose row y lies on reference row y + d
        py0, py1 = max(0, -d), min(h, rh - d)
        c = fftconvolve(ref[py0 + d:py1 + d], m[py0:py1, ::-1], mode='full', axes=1).sum(0)
        offs.append(int(np.argmax(c)) - (w - 1))
    # one canvas for all: pose k's top-left goes to (ox + offs[k], fy - feet[k])
    lefts = [offs[k] for k in range(len(sc))]
    rights = [offs[k] + sc[k].shape[1] for k in range(len(sc))]
    tops = [-feet[k] for k in range(len(sc))]
    pad_x, pad_top, pad_bot = 30, 30, 10
    ox = -min(lefts) + pad_x
    fy = -min(tops) + pad_top
    Wc = max(rights) - min(lefts) + 2 * pad_x
    Hc = fy + pad_bot + 1
    placed = []
    for k, p in enumerate(sc):
        c = np.zeros((Hc, Wc, 4), np.float32)
        x, y = ox + offs[k], fy - feet[k]
        c[y:y + p.shape[0], x:x + p.shape[1]] = p
        placed.append(c)
    # the anchor: the middle of the legs of the first walk pose
    m0 = placed[0][..., 3] > 0.3
    rows = np.nonzero(m0.any(1))[0]
    top0 = rows.min()
    low = m0[top0 + int(0.55 * (fy - top0)):fy + 1]
    xs = np.nonzero(low.any(0))[0]
    cx = (xs.min() + xs.max()) / 2.0
    return placed, fy, cx


def warp(P, fy, cx, dx=0.0, dy=0.0, sx=1.0, sy=1.0):
    """move a pose (dx, dy) and squash it (sx, sy) around its feet"""
    import cv2
    M = np.float32([[sx, 0, cx - sx * cx + dx], [0, sy, fy - sy * fy + dy]])
    h, w = P.shape[:2]
    return cv2.warpAffine(P, M, (w, h), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))


def strips(placed, fy, cx, size, swap=None):
    """the frames of every strip from the 8 lined-up poses; size: the boss's height in art px (moves scale with it)"""
    u = size / 300.0
    P = list(placed)
    for a, b in (swap or {}).items():
        P[a] = placed[b]
    walk = [warp(P[0], fy, cx, dy=-5 * u), warp(P[0], fy, cx, dy=-8 * u),
            warp(P[1], fy, cx, sx=1.035, sy=0.955), warp(P[1], fy, cx, dy=-2 * u),
            warp(P[2], fy, cx, dy=-5 * u), warp(P[2], fy, cx, dy=-8 * u),
            warp(P[3], fy, cx, sx=1.035, sy=0.955), warp(P[3], fy, cx, dy=-2 * u)]
    attack = [warp(P[1], fy, cx), warp(P[4], fy, cx, dy=-3 * u), warp(P[4], fy, cx, dy=-8 * u, sy=1.02),
              warp(P[4], fy, cx, dy=-11 * u, sy=1.03),
              warp(P[5], fy, cx, dx=6 * u, sx=1.05, sy=0.94), warp(P[5], fy, cx, dx=4 * u, sx=1.02, sy=0.98),
              warp(P[5], fy, cx, dx=2 * u), warp(P[3], fy, cx)]
    attack2 = [warp(P[3], fy, cx), warp(P[1], fy, cx, dx=-4 * u, sy=0.98), warp(P[1], fy, cx, dx=-8 * u, sy=0.96),
               warp(P[1], fy, cx, dx=-10 * u, sy=0.95),
               warp(P[6], fy, cx, dx=10 * u, sx=1.06, sy=0.96), warp(P[6], fy, cx, dx=7 * u, sx=1.03),
               warp(P[6], fy, cx, dx=3 * u), warp(P[1], fy, cx)]
    rng = np.random.default_rng(7)
    roar = []
    for i in range(NF):
        j = rng.uniform(-1, 1, 2) * 2.2 * u
        k = 1.0 + 0.025 * np.sin(i * np.pi / 2)
        roar.append(warp(P[7], fy, cx, dx=j[0], dy=j[1], sx=k, sy=k))
    return dict(walk=walk, attack=attack, attack2=attack2, roar=roar)


def make(name):
    p = NA.BOSSES[name]
    poses = cut_poses(SHEETS.format(name))
    os.makedirs(POSES, exist_ok=True)
    approved = NA.load(name, p['src'])
    g = NA.geometry(approved)
    area_ok = float((approved[..., 3] > 0.3).sum())
    area_walk = float(np.median([(q[..., 3] > 0.3).sum() for q in poses[:4]]))
    s = (area_ok / area_walk) ** 0.5
    placed, fy, cx = align(poses, s)
    for k, q in enumerate(placed):                               # the lined-up poses, for checking and reuse
        NA.save([q], POSES + f'{name}_pose_{k + 1}.png')
    frames = strips(placed, fy, cx, g['foot'] - g['top'] + 1, SWAP.get(name))
    os.makedirs(OUT, exist_ok=True)
    for role, fr in frames.items():
        NA.save(fr, OUT + f'{name}_{role}.png')
    # death: from the approved picture, as before
    h, w = approved.shape[:2]
    Pd, gp = NA.pad(approved, g, int(0.3 * w), int(0.3 * w), int(0.3 * h), 8)
    dfiles, dmeta = [], None
    for v in range(2):
        df, dmeta = NA.death(Pd, gp, p, seed=101 * v + len(name))
        fn = f'{name}_death_{v}.png'
        NA.save(df, OUT + fn)
        dfiles.append(fn)
    on_screen = p['h'] / float(g['foot'] - g['top'] + 1)
    Hc, Wc = placed[0].shape[:2]
    return dict(on_screen=round(on_screen, 4), height_on_screen=p['h'], frame_size=[Wc, Hc], style='poses',
                poses=True, pose_scale=round(s, 4), sheet=f'enemies/boss/poses/gemini/gemini_{name}_poses.png',
                walk=dict(file=f'{name}_walk.png', frames=NF, fps=FPS['walk'], loop=True, stomp_frames=[2, 6]),
                attack=dict(file=f'{name}_attack.png', frames=NF, fps=FPS['attack'], hit_frame=4),
                attack2=dict(file=f'{name}_attack2.png', frames=NF, fps=FPS['attack2'], hit_frame=4),
                roar=dict(file=f'{name}_roar.png', frames=NF, fps=FPS['roar'], loop=True),
                feet_y=int(fy), center_x=round(float(cx), 1),
                death=dict(files=dfiles, frames=NA.DF, fps=NA.DFPS, **dmeta), fly_height_on_screen=0)


def preview(names, meta):
    rows = []
    for n in names:
        m = meta[n]
        fw, fh = m['frame_size']
        k = 150.0 / fh
        row = []
        for role in ('walk', 'attack', 'attack2', 'roar'):
            im = Image.open(OUT + m[role]['file'])
            row.append(im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS))
        rows.append(row)
    W = max(sum(r.width for r in row) + 20 * len(row) for row in rows) + 20
    H = sum(row[0].height + 20 for row in rows) + 20
    out = Image.new('RGBA', (W, H), (246, 236, 220, 255))
    y = 10
    for row in rows:
        x = 10
        for im in row:
            out.alpha_composite(im, (x, y))
            x += im.width + 20
        y += row[0].height + 20
    out.save(OUT + 'boss_poses_preview.png')


if __name__ == '__main__':
    names = sys.argv[1:] or [n for n in NA.BOSSES if os.path.exists(SHEETS.format(n))]
    jpath = OUT + 'bosses.json'
    meta = json.load(open(jpath)) if os.path.exists(jpath) else {}
    for n in names:
        meta[n] = make(n)
        m = meta[n]
        print(n, 'scale', m['pose_scale'], 'frame', m['frame_size'], 'feet', m['feet_y'], 'x', m['center_x'])
    json.dump(meta, open(jpath, 'w'), indent=1)
    preview([n for n in meta if meta[n].get('poses')], meta)
