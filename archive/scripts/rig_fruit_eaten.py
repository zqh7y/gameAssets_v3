"""'Eaten' animation for each fruit, from its scared (>  <) drawing at the walk size.
10 frames: hit (squash), jump of fright, land, shake left, shake right, squish, squish more,
flat (legs splayed out from under it), flatter and fading, gone. No juice on the floor
(that look is on hold until Artem describes it)."""
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, '/home/claude/scripts')
import rig_fruit as RF

OUT = '/home/claude/squished_assets/anim'
NF = 10
MARGIN = 30
SPEC = {
    'cherry':      dict(scared='cherry_ant_02'),
    'grape':       dict(scared='grape_tomato_05'),
    'malina':      dict(scared='malina_02'),
    'malina_mini': dict(scared='malina_07'),
    'tomato':      dict(scared='grape_tomato_03'),
    'potato':      dict(scared='potato_fastant_04'),
    'avocado':     dict(scared='avocado_03', has_legs=True),
    'avocado_pit': dict(scared='avocado_06', pit=True, size_from='avocado_01'),
}
# dx (share of width), lift (share of height), rot deg, sx, sy, squash (0..1), alpha
KEYS = [(0.00, 0.00, 0, 1.12, 0.90, 0.00, 1.0),
        (0.00, 0.10, 0, 0.93, 1.08, 0.00, 1.0),
        (0.00, 0.00, 0, 1.10, 0.92, 0.00, 1.0),
        (-0.03, 0.00, 7, 1.00, 1.00, 0.00, 1.0),
        (0.03, 0.00, -7, 1.00, 1.00, 0.00, 1.0),
        (0.00, 0.00, 0, 1.18, 0.78, 0.35, 1.0),
        (0.00, 0.00, 0, 1.38, 0.55, 0.70, 1.0),
        (0.00, 0.00, 0, 1.60, 0.30, 1.00, 1.0),
        (0.00, 0.00, 0, 1.75, 0.18, 1.00, 0.55),
        (0.00, 0.00, 0, 1.80, 0.12, 1.00, 0.0)]


def trim(arr):
    al = arr[..., 3] > 8
    ys, xs = np.where(al)
    return arr[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def resize_arr(arr, s):
    img = RF.to_img(arr).convert('RGBa')
    img = img.resize((max(1, int(round(img.width * s))), max(1, int(round(img.height * s)))), Image.LANCZOS)
    return np.asarray(img.convert('RGBA')).astype(float)


def walk_rig_info(name):
    spec = RF.FRUITS[name]
    full = RF.load(spec['full'])
    legs = [RF.load(n) for n in spec['legs']]
    thick = np.median([RF.leg_thickness(l) for l in legs])
    body, hips, foot_y, bb = RF.split_body(full, thick)
    sides = [RF.foot_side(l) for l in legs]
    if sides[0] > sides[1]:
        legs = legs[::-1]
    return dict(body=body, hips=hips, vis=foot_y - bb, bb=bb, legs=legs, thick=thick)


def leg_junction(leg, vis):
    a = leg[..., 3] > 128
    ys, xs = np.where(a)
    fy = ys.max()
    jy = int(round(fy - vis))
    rows = [y for y in range(jy - 2, jy + 3) if 0 <= y < a.shape[0] and a[y].any()]
    jx = float(np.mean([np.where(a[y])[0].mean() for y in rows])) if rows else xs.mean()
    return jx, float(jy), float(fy)


def make(name, spec):
    pit = spec.get('pit', False)
    if pit:
        ref = trim(RF.load(spec['size_from']))
        scared = trim(RF.load(spec['scared']))
        scared = resize_arr(scared, ref.shape[1] / scared.shape[1])
        body = scared
        hips, legs, vis = [], [], 0.0
    else:
        w = walk_rig_info(name)
        if spec.get('has_legs'):
            full = RF.load(spec['scared'])
            body, hips_s, foot_y, bb = RF.split_body(full, w['thick'])
            s = w['body'].shape[1] / body.shape[1]
            body = resize_arr(body, s)
            hips = [(x * s, y * s) for x, y in hips_s]
            vis = (foot_y - bb) * s
        else:
            scared = trim(RF.load(spec['scared']))
            s = w['body'].shape[1] / scared.shape[1]
            body = resize_arr(scared, s)
            bw_w = w['body'].shape[1]
            hips = []
            for hx, hy in w['hips']:
                x = hx / bw_w * body.shape[1]
                col = np.where(body[:, int(round(x)), 3] > 128)[0]
                hips.append((x, float(col.max()) - 2.0))
            vis = w['vis']
        legs = w['legs']
    bh, bw = body.shape[:2]
    body_img = RF.to_img(body)
    bottom = max(np.where(body[..., 3] > 128)[0])
    W = int(bw * 1.9 + 2 * MARGIN)
    H = int(bh + vis + 0.12 * bh + 2 * MARGIN)
    ground = H - MARGIN
    cx = W / 2.0
    # padded legs and their junction rows (where they come out from under the body)
    PADL = 60
    leg_imgs, juncs = [], []
    for l in legs:
        h, wl = l.shape[:2]
        pad = np.zeros((h + 2 * PADL, wl + 2 * PADL, 4))
        pad[PADL:PADL + h, PADL:PADL + wl] = l
        j = leg_junction(pad, vis)
        # keep only the part of the leg that shows below the body (plus a little overlap),
        # so a splayed leg never pokes out on the inner side under a flattened body
        cut_y = int(max(0, j[1] - 0.12 * vis - 3))
        pad[:cut_y, :, 3] = 0
        leg_imgs.append(RF.to_img(pad))
        juncs.append(j)
    frames = []
    for (dxs, lifts, rot, sx, sy, sq, alpha) in KEYS:
        canvas = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        if alpha <= 0:
            frames.append(canvas)
            continue
        hb = vis * (1 - sq)                         # body bottom height above the ground
        lift = lifts * bh
        # body: scale about its bottom centre, rotate about it, place it hb + lift above ground
        anchor = np.array([bw / 2.0, float(bottom)])
        th = np.deg2rad(rot)
        R = np.array([[np.cos(th), np.sin(th)], [-np.sin(th), np.cos(th)]])
        M = R @ np.diag([sx, sy])
        target = np.array([cx + dxs * bw, ground - hb - lift])
        t_vec = target - M @ anchor
        Minv = np.linalg.inv(M)
        ti = -Minv @ t_vec
        bt = body_img.convert('RGBa').transform((W, H), Image.AFFINE,
                                                (Minv[0, 0], Minv[0, 1], ti[0], Minv[1, 0], Minv[1, 1], ti[1]),
                                                resample=Image.BICUBIC).convert('RGBA')
        # legs: hips follow the body; legs splay outward as the body comes down
        splay = np.degrees(np.arccos(np.clip(1 - sq, 0, 1)))
        for k, (img, (jx, jy, fy)) in enumerate(zip(leg_imgs, juncs)):
            hp = M @ np.array(hips[k]) + t_vec
            if sq > 0:
                # as it flattens, the legs move out to the edges of the squashed body
                edge = target[0] + (-1 if k == 0 else 1) * 0.5 * bw * sx * 0.80
                hp = np.array([hp[0] + (edge - hp[0]) * sq, hp[1]])
            ang = -splay if k == 0 else splay           # left leg kicks out left, right leg right
            sy_leg = 1.0
            limg = img
            if lifts > 0:                               # dangling while in the air
                ang += (-6 if k == 0 else 6)
            if ang:
                limg = img.convert('RGBa').rotate(ang, resample=Image.BICUBIC, center=(jx, jy)).convert('RGBA')
            canvas.alpha_composite(limg, (int(round(hp[0] - jx)), int(round(hp[1] - jy))))
        canvas.alpha_composite(bt)
        if alpha < 1:
            a = np.asarray(canvas).copy()
            a[..., 3] = (a[..., 3] * alpha).astype(np.uint8)
            canvas = Image.fromarray(a, 'RGBA')
        frames.append(canvas)
    sheet = Image.new('RGBA', (W * NF, H), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        f.save(f'{OUT}/{name}_eaten_{i}.png')
        sheet.paste(f, (i * W, 0))
    sheet.save(f'{OUT}/{name}_eaten_sheet.png')
    print(name, 'frame', (W, H), 'ground', ground, 'vis', round(vis, 1))
    return frames


if __name__ == '__main__':
    for n in (sys.argv[1:] or list(SPEC)):
        make(n, SPEC[n])
