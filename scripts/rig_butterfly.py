"""The butterfly: it flies over everything, zig-zags, lands on a fruit and drinks its juice.
Built from its Gemini parts (body without wings, the wing pair, and a darker copy of the wings for the far pair);
nothing is redrawn. Its tongue (a thin dark line, like its antennae) is drawn while it drinks.

Flap: the wing pair is squashed about its root at the thorax, from fully up through edge-on to just past flat and back;
the body rises while the wings push down. The far pair moves a moment later, a little behind and darker.

Animations (face right; flip to go left):
  fly    8 frames, 18 fps, loop
  drink  12 frames, 12 fps, loop: landed and leaning in, wings up and gently opening, the tongue down in the fruit,
         pumping
The perch point (where it sits on the fruit) and the tongue tip are saved for every drink frame.

python3 rig_butterfly.py   writes anim_export/butterfly_{fly,drink}.png and butterfly.json"""
import json
import os
import numpy as np
from PIL import Image, ImageDraw

P = '/home/claude/squished_assets/enemies/butterfly/parts/'
EXPORT = '/home/claude/squished_assets/anim_export/'
PAD = 60
BODY_OFF = np.array([97.0, 40.0])          # the body part inside the whole drawing
WINGS_OFF = np.array([0.0, 3.0])           # the wing pair inside the whole drawing
WING_ROOT = np.array([172.0, 195.0])       # where the wings meet the thorax, in the wing drawing
FAR_SHIFT = np.array([12.0, -6.0])         # the far pair sits a little further back
MOUTH = np.array([226.0, 207.0])           # under the head (whole drawing)
PERCH = np.array([112.0, 288.0])           # the tip of the abdomen: it sits here on a fruit
UNIT_SCALE = 0.181                         # 0.9 x 0.9 tiles on the 18 x 32 map
TONGUE_RGB = (38, 40, 58)
DRINK_TILT = -16.0                         # while drinking it leans its head down to the fruit (about the perch)
TONGUE_W = 7.0

_img = {}


def part(name):
    if name not in _img:
        _img[name] = Image.open(P + name + '.png').convert('RGBA')
    return _img[name]


def affine(canvas_size, img, src_pivot, dst_pivot, ang=0.0, sx=1.0, sy=1.0):
    th = np.deg2rad(ang)
    c, s = np.cos(th), np.sin(th)
    M = np.array([[c * sx, s * sy], [-s * sx, c * sy]])
    Mi = np.linalg.inv(M)
    a, b = Mi[0]
    d, e = Mi[1]
    cc = src_pivot[0] - (a * dst_pivot[0] + b * dst_pivot[1])
    f = src_pivot[1] - (d * dst_pivot[0] + e * dst_pivot[1])
    return img.convert('RGBa').transform(canvas_size, Image.AFFINE, (a, b, cc, d, e, f),
                                         resample=Image.BICUBIC).convert('RGBA')


def wing_layer(size, name, root_dst, sy, ang):
    img = part(name)
    if abs(sy) < 0.04:                                      # edge-on: a thin sliver
        sy = 0.04 if sy >= 0 else -0.04
    return affine(size, img, WING_ROOT, root_dst, ang, 1.0, sy)


def tongue(size, pts, width=5.0, ss=4):
    """a smooth thin dark line through pts, with round ends"""
    W, H = size
    lay = Image.new('RGBA', (W * ss, H * ss))
    d = ImageDraw.Draw(lay)
    pts = np.asarray(pts, float)
    t = np.linspace(0, 1, 40)
    # Catmull-Rom through the points
    P0 = np.vstack([pts[0], pts, pts[-1]])
    curve = []
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = P0[i], P0[i + 1], P0[i + 2], P0[i + 3]
        for u in t[:-1] if i < len(pts) - 2 else t:
            curve.append(0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u +
                                (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3))
    curve = [(x * ss, y * ss) for x, y in curve]
    w = int(round(width * ss))
    d.line(curve, fill=TONGUE_RGB + (255,), width=w, joint='curve')
    for x, y in (curve[0], curve[-1]):
        d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=TONGUE_RGB + (255,))
    return lay.resize((W, H), Image.LANCZOS)


def frame(t, mode='fly'):
    W0, H0 = part('whole').size
    size = (W0 + 2 * PAD, H0 + 2 * PAD)
    off = np.array([PAD, PAD], float)
    two_pi = 2 * np.pi
    if mode == 'fly':
        # the wings beat from fully up (1) down to just past flat (-0.3) and back
        sy_near = 0.35 + 0.65 * np.cos(two_pi * t)
        sy_far = 0.35 + 0.65 * np.cos(two_pi * (t - 0.08))
        bob = 7.0 * np.cos(two_pi * t)                     # low while the wings are up, high when they push down
        tilt = 3.0 * np.sin(two_pi * t)
    else:
        sy_near = 0.91 + 0.09 * np.cos(two_pi * t)         # wings up, gently opening and closing
        sy_far = 0.91 + 0.09 * np.cos(two_pi * (t - 0.08))
        bob = 1.2 * np.sin(2 * two_pi * t)                 # a small pump while it drinks
        tilt = 0.0
    shift = np.array([0.0, bob])
    root = WINGS_OFF + WING_ROOT + off + shift
    cv = Image.new('RGBA', size)
    # as in the approved drawing: the wings behind, the body in front of them
    cv.alpha_composite(wing_layer(size, 'wings_far', root + FAR_SHIFT, 0.92 * sy_far, tilt))
    cv.alpha_composite(wing_layer(size, 'wings_near', root, sy_near, tilt))
    body_pivot = BODY_OFF + np.array([60.0, 160.0]) + off
    body_img = part('body')
    cv.alpha_composite(affine(size, body_img, body_pivot - off - BODY_OFF, body_pivot + shift, tilt))
    info = {}
    if mode == 'drink':
        perch = PERCH + off
        cv = cv.rotate(DRINK_TILT, resample=Image.BICUBIC, center=tuple(perch))        # PIL: + is counter-clockwise
        th = np.deg2rad(DRINK_TILT)
        v = MOUTH + off + shift - perch
        m = perch + np.array([v[0] * np.cos(th) + v[1] * np.sin(th), -v[0] * np.sin(th) + v[1] * np.cos(th)])
        tip = perch + np.array([128.0, 8.0])
        pump = 2.5 * np.sin(2 * two_pi * t)
        pts = [m, m + np.array([9.0, 15.0 + pump * 0.5]), np.array([tip[0] + 7.0, tip[1] - 16.0 + pump]), tip]
        cv.alpha_composite(tongue(size, pts, width=TONGUE_W))
        info = dict(perch=[round(float(v), 1) for v in PERCH + off], tongue_tip=[round(float(v), 1) for v in tip])
    return cv, info


def export():
    os.makedirs(EXPORT, exist_ok=True)
    W0, H0 = part('whole').size
    out = dict(frame_size=[W0 + 2 * PAD, H0 + 2 * PAD], unit_scale=UNIT_SCALE, size_tiles=[0.9, 0.9], facing='right')
    for mode, n, fps in (('fly', 8, 18), ('drink', 12, 12)):
        frames, infos = [], []
        for i in range(n):
            im, inf = frame(i / n, mode)
            frames.append(im)
            infos.append(inf)
        w, h = frames[0].size
        sheet = Image.new('RGBA', (w * n, h))
        for i, f in enumerate(frames):
            sheet.alpha_composite(f, (i * w, 0))
        sheet.save(EXPORT + f'butterfly_{mode}.png', optimize=True)
        out[mode] = dict(file=f'butterfly_{mode}.png', frames=n, fps=fps, loop=True)
        if mode == 'drink':
            out[mode]['perch'] = infos[0]['perch']
            out[mode]['tongue_tip'] = infos[0]['tongue_tip']
    json.dump(out, open(EXPORT + 'butterfly.json', 'w'), indent=1)
    return out


if __name__ == '__main__':
    print(export())
