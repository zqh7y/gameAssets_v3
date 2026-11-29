"""The kitchen battle area, alive: clouds drift past the window, the basil sways a little, steam rises from the
kettle's spout and dust motes float in the window light. Everything loops seamlessly every T seconds.

Also writes the steam as a game strip (2 s loop) and the motes' dot, with their settings in layout.json."""
import json
import os
import sys
import numpy as np
import cv2
from PIL import Image

K = '/home/claude/squished_assets/battle_area/kitchen/'
L = K + 'layers/'
T = 16.0                        # loop length in seconds
STEAM_T = 2.0                   # the steam repeats every 2 s (16 s holds it 8 times)
SPOUT = (1047.0, 368.0)         # the top of the kettle's spout
BASIL_AMP, BASIL_T = 5.0, 4.0   # px of sway at the top, seconds per sway
lay = json.load(open(L + 'layout.json'))
W, H = lay['size']
room = Image.open(L + 'room_still.png').convert('RGBA')        # the room without anything that moves
PROPS = {}
for _p in lay.get('props', []):
    _im = Image.open(L + _p['file']).convert('RGBA')
    PROPS[_p['name']] = dict(img=_im, x=_p['x'], y=_p['y'], pivot=_p['pivot'])
sky = Image.open(L + 'window_sky.png').convert('RGBA')
clouds = [Image.open(L + c['file']).convert('RGBA') for c in lay['clouds']]
basil = Image.open(L + 'basil.png').convert('RGBA')
G = lay['window_glass']
PAD = 20


def cloud_x(k, t):
    c = lay['clouds'][k]
    start = G['x'] - c['w'] - PAD                     # fully hidden behind the left of the frame
    period = G['w'] + c['w'] + 2 * PAD                # ... to fully hidden on the right
    return start + ((c['x'] - start) + period * t / T) % period


def window(t):
    g = Image.new('RGBA', (G['w'], G['h']))
    g.alpha_composite(sky.crop((0, 0, G['w'], G['h'])))
    for k in (1, 0):                                   # the small cloud is further away
        x = cloud_x(k, t) - G['x']
        y = lay['clouds'][k]['y'] - G['y']
        g.paste(clouds[k], (int(round(x)), y), clouds[k]) if x < 0 else g.alpha_composite(clouds[k], (int(round(x)), y))
    return g


_basil_pm = None


def basil_frame(t):
    """sway: each row moves sideways, more the higher it is above the soil; a slight wave from bottom to top"""
    global _basil_pm
    if _basil_pm is None:
        a = np.asarray(basil).astype(np.float32)
        a[..., :3] *= a[..., 3:] / 255.0
        _basil_pm = a
    h, w = _basil_pm.shape[:2]
    soil = lay['basil']['soil_y'] - lay['basil']['y']
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    up = np.clip((soil - yy) / soil, 0, 1)
    dx = BASIL_AMP * up ** 1.6 * np.sin(2 * np.pi * (t / BASIL_T - 0.12 * up))
    out = cv2.remap(_basil_pm, xx - dx, yy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    al = np.maximum(out[..., 3:], 1e-3)
    rgb = np.where(out[..., 3:] > 0.5, out[..., :3] * 255.0 / al, 0)
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), out[..., 3]]).astype(np.uint8), 'RGBA')


_blobs = {}


def blob(r, a, warm=False):
    """a soft round puff: a white disc with a soft edge and a hint of a grey rim, alpha a (warm: a sunlit dust dot)"""
    key = (round(r * 2) / 2, round(a, 2), warm)
    if key not in _blobs:
        R = int(np.ceil(r * 1.6)) + 2
        yy, xx = np.mgrid[-R:R + 1, -R:R + 1].astype(np.float32)
        d = np.sqrt(xx ** 2 + yy ** 2) / r
        alpha = np.clip(1.25 - d, 0, 1) ** 1.2
        tone = 252 - 34 * np.clip((d - 0.62) / 0.38, 0, 1)    # a soft grey rim, like the art's soft lines
        img = np.dstack([tone, tone + 1, tone + 3, alpha * 255 * key[1]]) if not warm else \
            np.dstack([np.full_like(d, 255), np.full_like(d, 244), np.full_like(d, 200), alpha * 255 * key[1]])
        _blobs[key] = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), 'RGBA')
    return _blobs[key]


STEAM_N = 16                     # puffs per STEAM_T (close together, so they read as one wisp)


def steam_puffs(t):
    """(x, y, radius, alpha) of every steam puff at time t; periodic with STEAM_T"""
    life = 2.2
    dt = STEAM_T / STEAM_N
    rng = np.random.default_rng(11)
    params = [(rng.uniform(-1, 1), rng.uniform(0.85, 1.15), rng.uniform(0, 2 * np.pi)) for _ in range(STEAM_N)]
    out = []
    for i in range(-int(np.ceil(life / dt)) - 1, STEAM_N + 1):
        t0 = i * dt
        tt = (t % STEAM_T)
        for wrap in (0.0, STEAM_T, -STEAM_T):
            age = tt + wrap - t0
            if 0 <= age < life:
                side, size, ph = params[i % STEAM_N]
                q = age / life
                x = SPOUT[0] - 22 * q - 10 * q * side + 7 * np.sin(ph + 6.0 * q) * q
                y = SPOUT[1] + 1 - 125 * (1 - (1 - q) ** 1.5)
                r = (4 + 18 * (1 - (1 - q) ** 2)) * size
                a = min(1.0, age / 0.06) * (1.0 if q < 0.45 else max(0.0, 1 - (q - 0.45) / 0.55) ** 1.3) * 0.62
                out.append((x, y, r, a))
    return out


def draw_steam(im, t, origin=(0, 0)):
    for x, y, r, a in steam_puffs(t):
        b = blob(r, a)
        im.alpha_composite(b, (int(round(x - origin[0] - b.width / 2)), int(round(y - origin[1] - b.height / 2))))


MOTES = 26
_mrng = np.random.default_rng(5)
MOTE_P = [dict(cx=_mrng.uniform(250, 700), cy=_mrng.uniform(40, 470), ax=_mrng.uniform(10, 35), ay=_mrng.uniform(8, 26),
               kx=int(_mrng.integers(1, 3)), ky=int(_mrng.integers(1, 3)), ph=_mrng.uniform(0, 2 * np.pi),
               r=_mrng.uniform(2.0, 3.4), tw=int(_mrng.integers(2, 5))) for _ in range(MOTES)]


def draw_motes(im, t):
    for m in MOTE_P:
        u = 2 * np.pi * t / T
        x = m['cx'] + m['ax'] * np.sin(m['kx'] * u + m['ph'])
        y = m['cy'] + m['ay'] * np.sin(m['ky'] * u + m['ph'] * 1.7)
        a = 0.3 + 0.4 * (0.5 + 0.5 * np.sin(m['tw'] * u + m['ph'] * 2.3))
        b = blob(m['r'], a, warm=True)
        im.alpha_composite(b, (int(round(x - b.width / 2)), int(round(y - b.height / 2))))


def paste_clipped(im, lay_img, x, y):
    x, y = int(x), int(y)
    cx0, cy0 = max(0, -x), max(0, -y)
    if cx0 or cy0:
        lay_img = lay_img.crop((cx0, cy0, lay_img.width, lay_img.height))
        x, y = x + cx0, y + cy0
    w, h = min(lay_img.width, W - x), min(lay_img.height, H - y)
    if w > 0 and h > 0:
        im.alpha_composite(lay_img.crop((0, 0, w, h)), (x, y))


def draw_prop(im, name, sx=1.0, sy=1.0, rot=0.0, dx=0.0, dy=0.0, glint=None):
    """the prop scaled (sx, sy) and turned (rot degrees, counter-clockwise) about its pivot, then moved by (dx, dy)"""
    P = PROPS[name]
    pad = 10
    src = Image.new('RGBA', (P['img'].width + 2 * pad, P['img'].height + 2 * pad))
    src.alpha_composite(P['img'], (pad, pad))
    if glint is not None:
        src = glint(src, pad)
    px, py = P['pivot'][0] - P['x'] + pad, P['pivot'][1] - P['y'] + pad
    th = np.deg2rad(rot)
    c, s_ = np.cos(th), np.sin(th)
    M = np.array([[c * sx, s_ * sy], [-s_ * sx, c * sy]])
    Mi = np.linalg.inv(M)
    a, b = Mi[0]
    d, e = Mi[1]
    # out(u) = src(pivot + Mi (u - pivot - shift))
    ox, oy = px + dx, py + dy
    cc = px - (a * ox + b * oy)
    f = py - (d * ox + e * oy)
    out = src.convert('RGBa').transform(src.size, Image.AFFINE, (a, b, cc, d, e, f), resample=Image.BICUBIC).convert('RGBA')
    paste_clipped(im, out, P['x'] - pad, P['y'] - pad)


def sweep(phase, width_frac=0.22, strength=0.42, light_only=150):
    """a soft white shine band crossing the sprite diagonally; phase 0..1 = its position"""
    def apply(src, pad):
        a = np.asarray(src).astype(np.float32)
        h, w = a.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        u = (xx / w + yy / h * 0.6) / 1.6                     # 0 at the top-left corner, 1 at the bottom-right
        cpos = -0.25 + 1.5 * phase
        band = np.exp(-((u - cpos) / (width_frac * 0.5)) ** 2) * strength
        lit = (a[..., :3].mean(-1) > light_only) & (a[..., 3] > 240)   # shine only on the light, solid parts
        k = (band * lit)[..., None]
        a[..., :3] = a[..., :3] * (1 - k) + 255 * k
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')
    return apply


def hop(tau, start, dur, height):
    """a little jump: 0 before and after, up to height in the middle"""
    q = (tau - start) / dur
    return height * 4 * q * (1 - q) if 0 <= q <= 1 else 0.0


def draw_props(im, t):
    if not PROPS:
        return
    two_pi = 2 * np.pi
    # the shelf hangs on a rope: it swings a little, like a slow pendulum
    draw_prop(im, 'shelf', rot=0.45 * np.sin(two_pi * t / 4.0))
    # the fruit bowl and the jam jar breathe slowly (they stand still at the bottom)
    b = np.sin(two_pi * t / 3.2 + 1.2)
    draw_prop(im, 'bowl', sx=1 - 0.010 * b, sy=1 + 0.020 * b)
    j = np.sin(two_pi * t / 3.2)
    jam_shine = (t % 4.0) / 0.7 if (t % 4.0) < 0.7 else None
    draw_prop(im, 'jam', sx=1 - 0.015 * j, sy=1 + 0.030 * j,
              glint=sweep(jam_shine) if jam_shine is not None else None)
    # salt and pepper rock from side to side, out of step
    draw_prop(im, 'shaker_salt', rot=3.0 * np.sin(two_pi * t / 1.6))
    draw_prop(im, 'shaker_pepper', rot=-3.0 * np.sin(two_pi * t / 1.6 + 0.6))
    # the kettle's lid rattles as it boils, in step with the steam
    tau = t % STEAM_T
    h = hop(tau, 0.10, 0.24, 5.0) + hop(tau, 0.42, 0.18, 3.0) + hop(tau, 1.10, 0.16, 2.0)
    tilt = (hop(tau, 0.10, 0.24, 5.0) - hop(tau, 0.42, 0.18, 3.0) * 1.15 + hop(tau, 1.10, 0.16, 2.0) * 0.75)
    draw_prop(im, 'kettle_lid', rot=tilt, dy=-h)


_kettle_mask = None


def kettle_shine(im, t):
    """every 8 s a soft shine slides across the kettle's body (the body itself does not move)"""
    global _kettle_mask
    ph = (t % 8.0 - 3.0) / 0.8
    if not 0 <= ph <= 1:
        return
    box = (1062, 396, 1262, 522)
    reg = im.crop(box)
    if _kettle_mask is None:
        a = np.asarray(room.crop(box)).astype(np.float32)
        yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]].astype(np.float32)
        ell = ((xx - 103) / 95) ** 2 + ((yy - 64) / 60) ** 2 < 1
        _kettle_mask = ell & (a[..., :3].mean(-1) > 185) & (a[..., 3] > 250)
    lit = sweep(ph, width_frac=0.25, strength=0.38, light_only=0)(reg, 0)
    out = np.asarray(reg).copy()
    out[_kettle_mask] = np.asarray(lit)[_kettle_mask]
    im.paste(Image.fromarray(out, 'RGBA'), box[:2])


def window_sheen(g, t):
    """every 8 s a broad, faint shine crosses the window glass"""
    ph = (t % 8.0 - 5.0) / 1.2
    if not 0 <= ph <= 1:
        return g
    return sweep(ph, width_frac=0.35, strength=0.20, light_only=0)(g, 0)


def frame(t):
    im = Image.new('RGBA', (W, H))
    im.alpha_composite(window_sheen(window(t), t), (G['x'], G['y']))
    im.alpha_composite(room)
    kettle_shine(im, t)
    draw_props(im, t)
    im.alpha_composite(basil_frame(t), (lay['basil']['x'], lay['basil']['y']))
    draw_steam(im, t)
    draw_motes(im, t)
    return im


def export_steam():
    """the steam on its own: a 2 s loop strip for the game, origin = the spout"""
    fps, n = 24, int(STEAM_T * 24)
    box = (int(SPOUT[0] - 95), int(SPOUT[1] - 175), int(SPOUT[0] + 45), int(SPOUT[1] + 30))
    w, h = box[2] - box[0], box[3] - box[1]
    sheet = Image.new('RGBA', (w * n, h))
    for i in range(n):
        fr = Image.new('RGBA', (w, h))
        draw_steam(fr, i / fps, origin=(box[0], box[1]))
        sheet.alpha_composite(fr, (i * w, 0))
    sheet.save(L + 'steam_loop.png', optimize=True)
    blob(2.4, 0.6, warm=True).save(L + 'mote.png')
    lay['steam'] = dict(file='steam_loop.png', frames=n, fps=fps, loop=True, x=box[0], y=box[1],
                        note='draw over the room; the puffs rise from the spout of the kettle')
    lay['motes'] = dict(file='mote.png', count=MOTES, area=[250, 40, 700, 470],
                        note='optional: tiny soft dots drifting slowly in the window light, each fading in and out')
    lay['clouds_motion'] = dict(direction='right', loop_seconds=T, hidden_margin=PAD,
                                note='each cloud slides right behind the glass and comes back in from the left')
    lay['basil_motion'] = dict(amplitude_px=BASIL_AMP, period_seconds=BASIL_T, pivot_y=lay['basil']['soil_y'],
                               note='sway: rows move sideways, more the higher above the soil')
    motion = {
        'shelf': 'swing: turn 0.45 deg * sin(2 pi t / 4 s) about the pivot (far above, where the rope hangs from)',
        'bowl': 'breathe: scale y 1 + 0.020 s, x 1 - 0.010 s about the pivot (its base), s = sin(2 pi t / 3.2 s + 1.2)',
        'jam': 'breathe: scale y 1 + 0.030 s, x 1 - 0.015 s about its base, s = sin(2 pi t / 3.2 s); a shine crosses it '
               'every 4 s (0.7 s)',
        'shaker_salt': 'rock: turn 3 deg * sin(2 pi t / 1.6 s) about its base',
        'shaker_pepper': 'rock: turn -3 deg * sin(2 pi t / 1.6 s + 0.6) about its base',
        'kettle_lid': 'rattle, in step with the 2 s steam loop: little hops of 5, 3 and 2 px starting at 0.10, 0.42 '
                      'and 1.10 s (0.24, 0.18, 0.16 s long), tilting 5, -3.5 and 1.5 deg with them; under it the still '
                      'room shows the dark opening of the kettle',
    }
    for pr in lay.get('props', []):
        pr['motion'] = motion.get(pr['name'], '')
    json.dump(lay, open(L + 'layout.json', 'w'), indent=1)
    return (w, h), n


if __name__ == '__main__':
    print('steam strip', export_steam())
