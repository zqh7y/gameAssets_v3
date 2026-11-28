"""Bite animation for the ants, built from their angry bite drawings (scaled to the walk size).
8 frames: rest, wind-up (head up, body back), strike (lunge forward, head down), chomp
(mandibles squeezed shut), hold, recover. Feet stay planted; legs are drawn fresh each frame
like the walk, attached where the drawn legs were."""
import os
import sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from skimage.morphology import skeletonize
sys.path.insert(0, '/home/claude/scripts')
import ant_body as AB
from ant_mouth import find_mouth
from rig_ant import leg_paths, ik, draw_leg, LEG_RGB, SS

P = '/home/claude/squished_assets/parts/'
OUT = '/home/claude/squished_assets/anim'
NF = 8
ANTS = {
    'ant_small':  dict(walk='cherry_ant_01', bite='cherry_ant_08'),
    'ant_fast':   dict(walk='potato_fastant_01', bite='potato_fastant_06'),
    'ant_strong': dict(walk='strong_queen_01', bite='strong_queen_00'),
    'ant_queen':  dict(walk='strong_queen_03', bite='strong_queen_05'),
}
# (dx as share of body length, rotation deg (+ = head up), stretch, mouth closed 0..1)
KEYS = [(0.00, 0.0, 1.00, 0.0),     # rest
        (-0.03, -3.0, 0.98, 0.0),   # crouch: body back, head down
        (-0.05, -5.0, 0.97, 0.0),
        (0.05, 5.0, 1.04, 0.4),     # lunge forward and up into the fruit
        (0.09, 9.0, 1.06, 1.0),     # chomp: mandibles shut (frame 4)
        (0.08, 7.0, 1.05, 0.8),     # hold, tearing the piece off
        (0.04, 3.0, 1.02, 0.3),
        (0.01, 0.0, 1.00, 0.0)]

def load(name):
    return np.asarray(Image.open(P + name + '.png').convert('RGBA')).astype(float)


def core_width(arr):
    body, info = AB.split_arr(arr)
    xs = np.where(info['core'].any(0))[0]
    return xs.max() - xs.min()


def scaled(arr, s):
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGBA').convert('RGBa')
    img = img.resize((int(round(img.width * s)), int(round(img.height * s))), Image.LANCZOS).convert('RGBA')
    return np.asarray(img).astype(float)


def squeeze_mouth(body, mouth, amount):
    """close the mouth by lifting the lower mandible: rows from the gap down move up by the
    gap height (fading out toward the back of the head and below the jaw); the upper jaw and
    the eyes do not move"""
    if amount <= 0 or mouth is None:
        return body
    h, w = body.shape[:2]
    g = mouth['h'] * amount
    cy = mouth['y']
    top = cy - mouth['h'] / 2.0                       # top of the gap
    head_top, head_bot, head_cy = mouth['head']
    head_h = head_bot - head_top
    jaw = 0.30 * head_h                               # lower jaw height, moves fully
    taper = 0.30 * head_h                             # then fades out
    x_back = mouth['x0'] - 0.55 * head_h              # no movement behind this
    x_full = mouth['x0'] - 0.10 * head_h              # full movement from here forward
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    fx = np.clip((xx - x_back) / max(1.0, x_full - x_back), 0, 1)
    fx = fx * fx * (3 - 2 * fx)
    d = yy - top
    fy = np.where(d < 0, 0.0, np.where(d <= mouth['h'] + jaw, 1.0, np.clip(1 - (d - mouth['h'] - jaw) / taper, 0, 1)))
    src_y = yy + g * fx * fy
    pm = body.copy()
    pm[..., :3] *= pm[..., 3:4] / 255.0
    out = np.zeros_like(body)
    for c in range(4):
        out[..., c] = ndi.map_coordinates(pm[..., c], [src_y, xx], order=1, mode='constant')
    a = out[..., 3:4] / 255.0
    out[..., :3] = np.where(a > 1e-3, out[..., :3] / np.maximum(a, 1e-3), 0)
    return out


def affine_img(img, M, t, size):
    """place img with forward map p' = M p + t onto a canvas of size; PIL needs the inverse"""
    Minv = np.linalg.inv(M)
    ti = -Minv @ t
    coeffs = (Minv[0, 0], Minv[0, 1], ti[0], Minv[1, 0], Minv[1, 1], ti[1])
    return img.convert('RGBa').transform(size, Image.AFFINE, coeffs, resample=Image.BICUBIC).convert('RGBA')


def rig(name, spec):
    walk_arr = load(spec['walk'])
    bite_arr = load(spec['bite'])
    s = core_width(walk_arr) / core_width(bite_arr)
    bite_arr = scaled(bite_arr, s)
    body, info = AB.split_arr(bite_arr)
    dt = ndi.distance_transform_edt(info['legs'])
    t = float(2 * np.median(dt[skeletonize(info['legs'])])) * 0.95
    legs = leg_paths(info['legs'])
    assert len(legs) == 6, (name, len(legs))
    feet_y = np.array([L['foot'][1] for L in legs])
    far = set(np.argsort(feet_y)[:3].tolist())
    mouth = find_mouth(body, info['core'])

    # light paper specks next to the removed legs (as in the walk rig)
    rgb = body[..., :3]
    lum = rgb.mean(-1)
    sat = rgb.max(-1) - rgb.min(-1)
    near = ndi.binary_dilation(info['legs'], iterations=14)
    paper = near & (lum > 120) & (sat < 60) & (body[..., 3] > 0)
    ext = body[..., 3] < 10
    lab_p, n_p = ndi.label(ndi.binary_dilation(paper, iterations=1) & (body[..., 3] > 0) & (lum > 60))
    for i in range(1, n_p + 1):
        m = lab_p == i
        if m.sum() > 300:
            continue
        if (ndi.binary_dilation(m, iterations=2) & ext).any():
            body[m, 3] = np.minimum(body[m, 3], np.clip((255 - lum[m]) / 235, 0, 1) * 255)
        else:
            body[m, 3] = 255
        body[m, :3] = LEG_RGB

    bh, bw = body.shape[:2]
    rear = [L for i, L in enumerate(legs) if L['hip'][0] <= sorted(l['hip'][0] for l in legs)[1]]
    pivot = np.mean([L['hip'] for L in rear], axis=0)
    pad_x = int(0.14 * bw)
    pad_t, pad_b = int(0.08 * bh), 6
    W, H = bw + 2 * pad_x, bh + pad_t + pad_b
    off = np.array([pad_x, pad_t], float)
    frames = []
    for (dxs, rot, st, closed) in KEYS:
        b = squeeze_mouth(body, mouth, closed)
        bimg = Image.fromarray(np.clip(b, 0, 255).astype(np.uint8), 'RGBA')
        th = np.deg2rad(rot)
        R = np.array([[np.cos(th), np.sin(th)], [-np.sin(th), np.cos(th)]])   # + = head up (screen)
        S = np.diag([st, 1 / np.sqrt(st)])
        M = R @ S
        T = np.array([dxs * bw, 0.0])
        t_vec = off + pivot + T - M @ pivot

        def fwd(p):
            return M @ p + t_vec
        layers = {'far': Image.new('RGBA', (W * SS, H * SS), (0, 0, 0, 0)),
                  'near': Image.new('RGBA', (W * SS, H * SS), (0, 0, 0, 0))}
        for i, L in enumerate(legs):
            hip = fwd(L['hip'])
            foot = L['foot'] + off                           # feet stay planted
            a = np.linalg.norm(L['knee'] - L['hip'])
            bb = np.linalg.norm(L['foot'] - L['knee'])
            straight = np.linalg.norm(L['foot'] - L['hip'])
            slack = max(1.0, (straight * 1.10) / (a + bb))
            a, bb = a * slack, bb * slack
            knee = ik(hip, foot, a, bb, L['bend'])
            toe = foot + np.array([L['toe'] * 0.11 * (a + bb), 0.0])
            draw_leg(ImageDraw.Draw(layers['far' if i in far else 'near']), [hip, knee, foot, toe], t)
        canvas = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        canvas.alpha_composite(layers['far'].resize((W, H), Image.LANCZOS))
        canvas.alpha_composite(affine_img(bimg, M, t_vec, (W, H)))
        canvas.alpha_composite(layers['near'].resize((W, H), Image.LANCZOS))
        frames.append(canvas)
    sheet = Image.new('RGBA', (W * NF, H), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        f.save(f'{OUT}/{name}_bite_{i}.png')
        sheet.paste(f, (i * W, 0))
    sheet.save(f'{OUT}/{name}_bite_sheet.png')
    mouth_out = None if mouth is None else (mouth['x1'] + pad_x, mouth['y'] + pad_t)
    print(name, 'scale %.2f' % s, 'frame', (W, H), 'mouth', mouth_out, 'ground', info['ground'] + pad_t)
    return frames, dict(W=W, H=H, mouth=mouth_out, ground=info['ground'] + pad_t, strike_dx=0.09 * bw)


if __name__ == '__main__':
    for n in (sys.argv[1:] or list(ANTS)):
        rig(n, ANTS[n])
