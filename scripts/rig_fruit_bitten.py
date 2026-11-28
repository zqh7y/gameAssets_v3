"""Fruits being eaten bite by bite (no squishing).
Every bite cuts a round piece with tooth scallops out of the side facing the ant (the left),
with a black outline along the new edge and the fruit's inside colour just under it.
Exports per fruit:
  {name}_bitten.png - 4 damage states: 0, 1, 2, 3 bites (for HP 100 / 75 / 50 / 25 %)
  {name}_eaten.png  - 32 frames at 12 fps, one ant eating it: trembles, bite at frames 4, 12
                      and 20 (each with a flinch), the rest is swallowed from frame 28, gone at 31.
                      Lines up with 4 loops of an ant's 8-frame bite (mandibles shut on frame 4)."""
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, '/home/claude/scripts')
import rig_fruit as RF
import rig_fruit_eaten as E

OUT = '/home/claude/squished_assets/anim'
MARGIN = 30
SS = 4
INSIDE = {
    'cherry': (238, 118, 132), 'grape': (204, 228, 150), 'malina': (250, 170, 186),
    'malina_mini': (250, 170, 186), 'tomato': (252, 140, 104), 'potato': (248, 232, 172),
    'avocado': (220, 234, 146), 'avocado_pit': (230, 194, 146),
}
LINE = (24, 18, 18)
# (x, y) as a share of the body's main blob box, radius as a share of its width
BITES = [(0.02, 0.62, 0.22), (0.07, 0.87, 0.21), (0.16, 0.38, 0.22)]
SWALLOW_AT = (0.10, 0.62)        # point the last piece is swallowed toward (in the exported strip)


def prepare(name):
    spec = E.SPEC[name]
    if spec.get('pit'):
        ref = E.trim(RF.load(spec['size_from']))
        body = E.trim(RF.load(spec['scared']))
        body = E.resize_arr(body, ref.shape[1] / body.shape[1])
        return dict(body=body, hips=[], legs=[], vis=0.0)
    w = E.walk_rig_info(name)
    if spec.get('has_legs'):
        body, hips_s, foot_y, bb = RF.split_body(RF.load(spec['scared']), w['thick'])
        s = w['body'].shape[1] / body.shape[1]
        body = E.resize_arr(body, s)
        hips = [(x * s, y * s) for x, y in hips_s]
        vis = (foot_y - bb) * s
    else:
        scared = E.trim(RF.load(spec['scared']))
        s = w['body'].shape[1] / scared.shape[1]
        body = E.resize_arr(scared, s)
        bw_w = w['body'].shape[1]
        hips = []
        for hx, hy in w['hips']:
            x = hx / bw_w * body.shape[1]
            col = np.where(body[:, int(round(x)), 3] > 128)[0]
            hips.append((x, float(col.max()) - 2.0))
        vis = w['vis']
    return dict(body=body, hips=hips, legs=w['legs'], vis=vis)


def main_blob_box(body):
    a = body[..., 3] > 128
    core = ndi.binary_opening(a, RF.disk(max(4, int(0.08 * a.shape[1]))))
    lab, n = ndi.label(core)
    sizes = ndi.sum(core, lab, range(1, n + 1))
    m = lab == (np.argmax(sizes) + 1)
    ys, xs = np.where(m)
    return xs.min(), ys.min(), xs.max(), ys.max()


def bite_shape(H4, W4, cx, cy, r):
    yy, xx = np.mgrid[0:H4, 0:W4].astype(float)
    m = (xx - cx) ** 2 + (yy - cy) ** 2 <= (0.80 * r) ** 2
    for ang in np.deg2rad([-62, -21, 21, 62]):          # tooth scallops on the inner edge
        sx, sy = cx + 0.52 * r * np.cos(ang), cy + 0.52 * r * np.sin(ang)
        m |= (xx - sx) ** 2 + (yy - sy) ** 2 <= (0.40 * r) ** 2
    return m


def bitten(body, n_bites, inside):
    if n_bites == 0:
        return body.copy()
    h, w = body.shape[:2]
    x0, y0, x1, y1 = main_blob_box(body)
    bw, bh = x1 - x0, y1 - y0
    b4 = np.asarray(RF.to_img(body).convert('RGBa').resize((w * SS, h * SS), Image.BICUBIC)).astype(float)
    cut = np.zeros((h * SS, w * SS), bool)
    for (fx, fy, fr) in BITES[:n_bites]:
        cut |= bite_shape(h * SS, w * SS, (x0 + fx * bw) * SS, (y0 + fy * bh) * SS, fr * bw * SS)
    d = ndi.distance_transform_edt(~cut) / SS
    ow = max(3.0, 0.032 * bw)
    fw = max(4.0, 0.060 * bw)
    alpha = b4[..., 3:4] / 255.0
    rgb = np.where(alpha > 1e-3, b4[..., :3] / np.maximum(alpha, 1e-3), 0)
    # keep the fruit's own outline: no flesh colour on its rim next to a bite
    rim = ndi.distance_transform_edt(b4[..., 3] > 128) / SS <= ow + 1.0
    inside_band = (d > ow) & (d <= ow + fw) & ~cut & ~rim
    t = np.clip((ow + fw - d) / 2.0, 0, 1)[..., None] * inside_band[..., None]
    rgb = rgb * (1 - 0.85 * t) + np.array(inside, float) * 0.85 * t
    line_band = (d <= ow) & ~cut
    lt = np.clip((ow - d) / 1.5 + 0.5, 0, 1)[..., None] * line_band[..., None]
    rgb = rgb * (1 - lt) + np.array(LINE, float) * lt
    a4 = b4[..., 3] * (~cut)
    out = np.dstack([rgb * (a4[..., None] / 255.0), a4])
    img = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), 'RGBa').resize((w, h), Image.LANCZOS).convert('RGBA')
    arr = np.asarray(img).astype(float).copy()
    # drop little islands the bites cut loose (bits of old outline), faint ones included
    solid = arr[..., 3] > 40
    lab, n = ndi.label(solid, np.ones((3, 3)))
    if n > 1:
        sizes = ndi.sum(solid, lab, range(1, n + 1))
        keep = np.zeros(n + 1, bool)
        keep[1:] = sizes >= 0.03 * sizes.max()
        kept = keep[lab] & (lab > 0)
    else:
        kept = solid
    anyalpha = arr[..., 3] > 0
    lab2, n2 = ndi.label(anyalpha, np.ones((3, 3)))
    good = np.unique(lab2[kept])
    mask = np.isin(lab2, good[good > 0])
    arr[~mask, 3] = 0
    arr[mask & ~ndi.binary_dilation(kept, iterations=2), 3] = 0
    return arr


def leg_visible(body, hip):
    """a leg stays while there is body right above its hip"""
    hx, hy = int(round(hip[0])), int(round(hip[1]))
    a = body[max(0, hy - 7):hy, max(0, hx - 3):hx + 4, 3]
    return a.size > 0 and (a > 128).mean() > 0.35


def canvas_size(P):
    bh, bw = P['body'].shape[:2]
    return int(bw * 1.9 + 2 * MARGIN), int(bh + P['vis'] + 0.12 * bh + 2 * MARGIN)


def render(P, body, dx=0.0, rot=0.0):
    """fruit standing on its legs; rot + = leaning to the right (away from a biting ant)"""
    bh, bw = body.shape[:2]
    vis = P['vis']
    W, H = canvas_size(P)
    ground = H - MARGIN
    cx = W / 2.0
    canvas = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    bottom = max(np.where(P['body'][..., 3] > 128)[0])
    anchor = np.array([bw / 2.0, float(bottom)])
    th = np.deg2rad(-rot)
    M = np.array([[np.cos(th), np.sin(th)], [-np.sin(th), np.cos(th)]])
    t_vec = np.array([cx + dx, ground - vis]) - M @ anchor
    Minv = np.linalg.inv(M)
    ti = -Minv @ t_vec
    bt = RF.to_img(body).convert('RGBa').transform((W, H), Image.AFFINE,
                                                   (Minv[0, 0], Minv[0, 1], ti[0], Minv[1, 0], Minv[1, 1], ti[1]),
                                                   resample=Image.BICUBIC).convert('RGBA')
    PADL = 60
    for k, l in enumerate(P['legs']):
        if not leg_visible(body, P['hips'][k]):
            continue
        hh, wl = l.shape[:2]
        pad = np.zeros((hh + 2 * PADL, wl + 2 * PADL, 4))
        pad[PADL:PADL + hh, PADL:PADL + wl] = l
        jx, jy, fy = E.leg_junction(pad, vis)
        pad[:int(max(0, jy - 0.12 * vis - 3)), :, 3] = 0
        hp = M @ np.array(P['hips'][k]) + t_vec
        canvas.alpha_composite(RF.to_img(pad), (int(round(hp[0] - jx)), int(round(ground - fy))))
    canvas.alpha_composite(bt)
    return canvas, (t_vec, M)


def swallow(img, point, s, alpha):
    """shrink the whole figure toward point (canvas coords) by factor s"""
    W, H = img.size
    px, py = point
    # forward: p' = point + s (p - point); inverse for PIL
    coeffs = (1 / s, 0, px - px / s, 0, 1 / s, py - py / s)
    out = img.convert('RGBa').transform((W, H), Image.AFFINE, coeffs, resample=Image.BICUBIC).convert('RGBA')
    if alpha < 1:
        a = np.asarray(out).copy()
        a[..., 3] = (a[..., 3] * alpha).astype(np.uint8)
        out = Image.fromarray(a, 'RGBA')
    return out


# per-frame plan of the 32-frame eaten strip: (stage, dx, rot, swallow scale or None)
FLINCH = [(3.0, 6.0), (2.0, 3.5), (1.0, 1.5), (0.0, 0.0)]


def plan():
    seq = []
    for f in range(32):
        if f < 4:
            seq.append((0, (-1.0 if f % 2 else 1.0), 0.0, None))         # trembling
        elif f < 28:
            stage = 1 + (f - 4) // 8
            k = (f - 4) % 8
            if k < 4:
                dx, rot = FLINCH[k]
            else:
                dx, rot = (0.6 if k % 2 else -0.6), 0.0
            seq.append((stage, dx, rot, None))
        else:
            seq.append((3, 0.0, 0.0, [0.62, 0.34, 0.12, 0.0][f - 28]))
    return seq


def body_point(P, body, frac, tv):
    t_vec, M = tv
    x0, y0, x1, y1 = main_blob_box(P['body'])
    p = np.array([x0 + frac[0] * (x1 - x0), y0 + frac[1] * (y1 - y0)])
    return M @ p + t_vec


def make(name):
    P = prepare(name)
    stages = [bitten(P['body'], k, INSIDE[name]) for k in range(4)]
    W, H = canvas_size(P)
    still = [render(P, s)[0] for s in stages]
    sheet = Image.new('RGBA', (W * 4, H), (0, 0, 0, 0))
    for i, im in enumerate(still):
        sheet.paste(im, (i * W, 0))
    sheet.save(f'{OUT}/{name}_bitten_sheet.png')
    frames = []
    for (stage, dx, rot, sw) in plan():
        im, tv = render(P, stages[stage], dx, rot)
        if sw is not None:
            pt = body_point(P, stages[3], SWALLOW_AT, tv)
            im = Image.new('RGBA', (W, H), (0, 0, 0, 0)) if sw <= 0 else swallow(im, pt, sw, 1.0 if sw > 0.3 else 0.85)
        frames.append(im)
    strip = Image.new('RGBA', (W * len(frames), H), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        strip.paste(f, (i * W, 0))
        f.save(f'{OUT}/{name}_eaten_{i}.png')
    strip.save(f'{OUT}/{name}_eaten_sheet.png')
    print(name, 'frame', (W, H), 'legs kept per stage', [sum(leg_visible(s, h) for h in P['hips']) for s in stages])
    return P, stages


if __name__ == '__main__':
    for n in (sys.argv[1:] or list(E.SPEC)):
        make(n)
