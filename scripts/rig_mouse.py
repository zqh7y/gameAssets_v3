"""The mouse: a fast fruit thief. Built from its Gemini parts (body, two leg drawings, tail); nothing is redrawn.

Legs hang under the belly and swing about hips hidden inside the body (the body covers their tops, as in the whole
drawing); the far legs are a little darker and higher. The tail is attached at the rear and waves. Gait: a bound,
the front pair together and the back pair together, half a cycle apart.

Animations (all face right; flip to go left):
  run    8 frames, 16 fps, loop
  grab   8 frames, 16 fps, once: it lunges with its head a little down, bites on frame 3, then lifts its head
  carry  8 frames, 14 fps, loop: running with the fruit in its mouth, head up, a heavier stride
The mouth point of every frame is saved, so the game can hang the stolen fruit there.

python3 rig_mouse.py   writes squished_assets/anim/mouse_*.png (frames) and anim_export/mouse_{run,grab,carry}.png"""
import json
import os
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

P = '/home/claude/squished_assets/enemies/mouse/parts/'
EXPORT = '/home/claude/squished_assets/anim_export/'
NF = 8
PAD = 26
# measured on the slim mouse (Gemini v2, picked by Artem; the round v1 is in squished_assets/unused/enemies/mouse_v1)
BODY_OFF = np.array([162.0, 1.0])          # where the body part sits in the whole drawing
GROUND = 250.0                             # feet line in the whole drawing
TAIL_ROOT = np.array([168.0, 158.0])       # the tail leaves the body here (whole drawing)
MOUTH = np.array([512.0, 168.0])           # under the nose
BACK_HIP_PIVOT = np.array([223.0, 210.0])  # the body dips its head about this point when it grabs
RUN_PIVOT = np.array([360.0, 214.0])       # the body bobs and rocks about this point (belly, middle)
LEG_SCALE = {'leg_front': 0.85, 'leg_back': 0.62}    # leg pieces -> the legs in the whole drawing
# name, sprite, hip x in the whole drawing, far?, phase
LEGS = [('back_far', 'leg_back', 263.0, True, 0.10), ('front_far', 'leg_front', 418.0, True, 0.60),
        ('back_near', 'leg_back', 211.0, False, 0.0), ('front_near', 'leg_front', 376.0, False, 0.50)]
UNIT_SCALE = 0.160          # a baby mouse: its body is 2.5x a small ant's (ants at half size, as in the clips),
                            # 1.2 x 0.7 tiles on the 18 x 32 map (tile 59.55 px); asked by Artem
GRAB_TILT = [0.0, -2.0, -4.5, -6.0, -3.0, 0.5, 3.0, 4.0]    # head angle per grab frame (up is +)
GRAB_LUNGE = [0.0, 9.0, 17.0, 21.0, 15.0, 9.0, 4.0, 0.0]    # body forward, px

_img = {}


def part(name):
    if name not in _img:
        _img[name] = Image.open(P + name + '.png').convert('RGBA')
    return _img[name]


def affine(canvas_size, img, src_pivot, dst_pivot, ang=0.0, sx=1.0, sy=1.0):
    """img scaled (sx, sy) then turned by ang degrees (counter-clockwise on screen) about src_pivot, which lands on
    dst_pivot; returns a layer the size of the canvas"""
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


def body_map(p, body_ang, body_pivot, body_shift, sx=1.0, sy=1.0):
    """where a point of the whole drawing lands after the body moves (same transform as the body)"""
    th = np.deg2rad(body_ang)
    c, s = np.cos(th), np.sin(th)
    M = np.array([[c * sx, s * sy], [-s * sx, c * sy]])
    return body_pivot + M @ (np.asarray(p, float) - body_pivot) + body_shift


def darker(img, k=0.78):
    a = np.asarray(img).astype(np.float32)
    a[..., :3] *= k
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')


def tail_root_end():
    """the tail drawing's thicker end is its root"""
    a = np.asarray(part('tail'))[..., 3] > 128
    dist = ndi.distance_transform_edt(a)
    H, W = a.shape
    left = dist[:, :12].max()
    right = dist[:, W - 12:].max()
    side = 'right' if right >= left else 'left'
    cols = np.where(a.any(0))[0]
    x = cols.max() - 2 if side == 'right' else cols.min() + 2      # just inside the end
    col = np.where(a[:, x])[0]
    return side, np.array([float(x), (col.min() + col.max()) / 2.0])


_tail_pm = None


def tail_wave(t, amp=9.0, speed=2.0):
    """the tail drawing bent by a travelling wave that grows toward the tip"""
    global _tail_pm
    import cv2
    if _tail_pm is None:
        a = np.asarray(part('tail')).astype(np.float32)
        a[..., :3] *= a[..., 3:] / 255.0
        pad = int(amp * 2 + 4)
        _tail_pm = np.pad(a, ((pad, pad), (0, 0), (0, 0)))
    side, root = tail_root_end()
    h, w = _tail_pm.shape[:2]
    pad = (h - part('tail').height) // 2
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    s = np.clip(np.abs(xx - root[0]) / w, 0, 1)
    dy = amp * s ** 1.3 * np.sin(2 * np.pi * speed * t - 2.6 * s)
    out = cv2.remap(_tail_pm, xx.astype(np.float32), (yy - dy).astype(np.float32), cv2.INTER_LINEAR,
                    borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    al = np.maximum(out[..., 3:], 1e-3)
    rgb = np.where(out[..., 3:] > 0.5, out[..., :3] * 255.0 / al, 0)
    img = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), out[..., 3]]).astype(np.uint8), 'RGBA')
    return img, root + np.array([0.0, pad])


def frame(t, mode='run'):
    """one frame; t in [0, 1) is the place in the cycle. Returns the image and the mouth point."""
    W0, H0 = part('whole').size
    size = (W0 + 2 * PAD, H0 + 2 * PAD)
    off = np.array([PAD, PAD], float)
    two_pi = 2 * np.pi
    if mode in ('run', 'carry'):
        heavy = mode == 'carry'
        bob = (4.0 if heavy else 6.0) * (0.5 - 0.5 * np.cos(2 * two_pi * t))
        tilt = (1.6 if heavy else 2.4) * np.sin(two_pi * t) + (4.0 if heavy else 0.0)
        st = 0.03 * np.sin(2 * two_pi * t)
        sx, sy = 1 + st, 1 - st
        swing = 22.0 if heavy else 27.0
        lift = 6.0 if heavy else 9.0
        body_pivot = RUN_PIVOT + off
        shift = np.array([0.0, -bob])
        leg_ang = {name: swing * np.sin(two_pi * (t + ph)) for name, _, _, _, ph in LEGS}
        leg_up = {name: lift * max(0.0, np.cos(two_pi * (t + ph))) for name, _, _, _, ph in LEGS}
        wave_t = t
    else:                                                     # grab: t is the frame / NF
        k = int(round(t * NF))
        # it lunges at the fruit with its head a little down, bites on frame 3, then lifts its head (ready to carry)
        tilt = GRAB_TILT[k]
        sx = sy = 1.0
        body_pivot = BACK_HIP_PIVOT + off
        shift = np.array([GRAB_LUNGE[k], 0.0])
        leg_ang = {name: None for name, _, _, _, _ in LEGS}        # feet stay planted while the body lunges
        leg_up = {name: 0.0 for name, _, _, _, _ in LEGS}
        wave_t = t * 0.5
    cv = Image.new('RGBA', size)
    # the far legs and the tail go behind the body, then the near legs, then the body over their tops
    for name, spr, hip_x, far, ph in LEGS:
        img = part(spr)
        if far:
            img = darker(img)
        k = LEG_SCALE[spr] * (0.94 if far else 1.0)
        piv_src = np.array([img.width * 0.42, img.height * 0.12])
        L = img.height * k * 0.88                                  # hip (hidden in the body) to the sole
        foot_y = GROUND - (6.0 if far else 0.0) + off[1]
        # the hip moves sideways with the body, but the planted foot stays on the ground (the leg's top is hidden
        # inside the body, so the leg can slide up and down there); a foot swinging forward is lifted
        hx = body_map(np.array([hip_x, GROUND - L]) + off, tilt if mode == 'grab' else tilt * 0.5, body_pivot,
                      np.array([shift[0], 0.0]))[0]
        th = leg_ang[name]
        if th is None:                                             # planted: the foot stays where it stood
            th = -np.rad2deg(np.arcsin(np.clip(shift[0] / L, -0.8, 0.8)))
        hip = np.array([hx, foot_y - L * np.cos(np.deg2rad(th)) - leg_up[name]])
        cv.alpha_composite(affine(size, img, piv_src, hip, th, k, k))
    tail, root = tail_wave(wave_t)
    root_dst = body_map(TAIL_ROOT + off, tilt, body_pivot, shift, sx, sy)
    cv.alpha_composite(affine(size, tail, root, root_dst, tilt * 0.6 + 4.0))
    cv.alpha_composite(affine(size, part('body'), body_pivot - off - BODY_OFF, body_pivot + shift, tilt, sx, sy))
    mouth = body_map(MOUTH + off, tilt, body_pivot, shift, sx, sy)
    return cv, mouth


def strip(mode, n=NF):
    frames, mouths = [], []
    for i in range(n):
        im, m = frame(i / n, mode)
        frames.append(im)
        mouths.append([round(float(m[0]), 1), round(float(m[1]), 1)])
    return frames, mouths


def export():
    os.makedirs(EXPORT, exist_ok=True)
    info = {}
    W0, H0 = part('whole').size
    for mode, fps, loop in (('run', 16, True), ('grab', 16, False), ('carry', 14, True)):
        frames, mouths = strip(mode)
        w, h = frames[0].size
        sheet = Image.new('RGBA', (w * len(frames), h))
        for i, f in enumerate(frames):
            sheet.alpha_composite(f, (i * w, 0))
        sheet.save(EXPORT + f'mouse_{mode}.png', optimize=True)
        info[mode] = dict(file=f'mouse_{mode}.png', frames=len(frames), fps=fps, loop=loop, mouth=mouths)
        if mode == 'grab':
            info[mode]['bite_frame'] = 3
    info.update(frame_size=[W0 + 2 * PAD, H0 + 2 * PAD], ground_y=GROUND + PAD, unit_scale=UNIT_SCALE,
                size_tiles=[1.2, 0.7], facing='right')
    json.dump(info, open(EXPORT + 'mouse.json', 'w'), indent=1)
    return info


if __name__ == '__main__':
    info = export()
    print({k: (v['frames'], v['fps']) if isinstance(v, dict) else v for k, v in info.items()})
