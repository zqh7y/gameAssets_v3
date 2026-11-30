"""Animations for the 5 enemies Artem approved on Nov 29 (ladybug, firebug, hedgehog, squirrel, wasp), made from their
single Gemini pictures (squished_assets/enemies/<name>/<name>.png): no new drawing, only the approved art moved.

  walk   8 frames, loop: the body bobs while the feet stay planted and the legs swing (front and back legs in turn);
         the hedgehog rocks, the squirrel bounds, the wasp hovers with buzzing wings (its "fly" strip)
  bite   8 frames: a lunge at the cherry, the bite lands on frame 4 (index 4, like the ants); the wasp stings
  death  22 frames at 24 fps, 2 versions: a squash and a white flash, then it pops into pieces that fly out, land on the
         floor and fade (the wasp's pieces fall from where it flew); the juice splash starts on "splash_frame"

Everything is in the art's own pixels, like every other strip; multiply by "on_screen" from new_enemies.json to put it
on the main screen. python3 new_enemy_anim.py writes squished_assets/anim_export/new_enemies/ and a preview sheet.

Nov 30: Artem made every enemy an ant. "python3 new_enemy_anim.py ants" animates the mixed ants he kept (fire ant, wasp
ant, butterfly ant) into anim_export/ant_enemies/, and "python3 new_enemy_anim.py bosses" the 6 mutant ant bosses into
anim_export/bosses/. The Nov 29 animals (the default set) are dropped; their files are in squished_assets/unused/."""
import sys
import json
import os
import cv2
import numpy as np
from PIL import Image

E = '/home/claude/squished_assets/enemies/'
OUT = '/home/claude/squished_assets/anim_export/new_enemies/'
FALL_ON_SCREEN = 200                  # the wasp flies about 200 px over the counter (Artem approved the sizes)
NEW = {   # height on screen in px (approved), the walk style, and how far things move (art px)
    'ladybug':  dict(h=66,  style='bug',    leg=11, bob=5,  tilt=1.5, lunge=34, pieces=6, fps=18),
    'firebug':  dict(h=58,  style='bug',    leg=13, bob=4,  tilt=1.2, lunge=34, pieces=6, fps=24),
    'hedgehog': dict(h=95,  style='waddle', leg=3,  bob=3,  tilt=3.0, lunge=18, pieces=7, fps=14),
    'squirrel': dict(h=120, style='gallop', leg=6,  bob=14, tilt=6.0, lunge=22, pieces=7, fps=18),
    'wasp':     dict(h=62,  style='fly',    leg=5,  bob=7,  tilt=3.0, lunge=30, pieces=6, fps=24),
}
# Nov 30: the mixed ants Artem kept (normal size, the clean style) and the mutant ant bosses (sketchy, big).
# wing: the wings are above this part of the height and left of this part of the width (they beat)
ANTS = {
    'fire_ant':      dict(h=62,  style='bug', leg=12, bob=4, tilt=1.2, lunge=30, pieces=6, fps=24),
    'wasp_ant':      dict(h=72,  style='fly', leg=5,  bob=7, tilt=3.0, lunge=30, pieces=6, fps=24, wing=(0.42, 0.66)),
    'butterfly_ant': dict(h=100, style='fly', leg=4,  bob=8, tilt=3.0, lunge=26, pieces=7, fps=18, wing=(0.55, 0.62)),
}
BOSSES = {
    'boss_brute':       dict(h=175, style='waddle', leg=5,  bob=6, tilt=3.5, lunge=38, pieces=9, fps=10, src='boss/boss_brute'),
    'boss_warrior':     dict(h=160, style='bug',    leg=10, bob=5, tilt=1.5, lunge=40, pieces=9, fps=12, src='boss/boss_warrior'),
    'boss_mandible':    dict(h=165, style='bug',    leg=10, bob=5, tilt=1.5, lunge=42, pieces=9, fps=12, src='boss/boss_mandible'),
    'boss_king':        dict(h=165, style='bug',    leg=10, bob=5, tilt=1.5, lunge=36, pieces=9, fps=12, src='boss/boss_king'),
    'boss_quad':        dict(h=175, style='waddle', leg=6,  bob=6, tilt=3.0, lunge=38, pieces=9, fps=10, src='boss/boss_quad'),
    'boss_radioactive': dict(h=170, style='bug',    leg=9,  bob=5, tilt=1.5, lunge=36, pieces=9, fps=11, src='boss/boss_radioactive'),
}
SETS = {'nov29': (NEW, 'new_enemies', 'new_enemies.json'), 'ants': (ANTS, 'ant_enemies', 'ant_enemies.json'),
        'bosses': (BOSSES, 'bosses', 'bosses.json')}
NF, DF, DFPS = 8, 22, 24


def load(name, src=None):
    a = np.asarray(Image.open(E + (src or f'{name}/{name}') + '.png').convert('RGBA')).astype(np.float32) / 255.0
    a[..., :3] *= a[..., 3:4]                     # premultiplied, so moved edges stay clean
    return a


def save(frames, path):
    h, w = frames[0].shape[:2]
    strip = np.zeros((h, w * len(frames), 4), np.float32)
    for i, f in enumerate(frames):
        strip[:, i * w:(i + 1) * w] = f
    al = strip[..., 3:4]
    rgb = np.where(al > 1e-4, strip[..., :3] / np.maximum(al, 1e-4), 0)
    out = np.clip(np.concatenate([rgb, al], -1) * 255 + 0.5, 0, 255).astype(np.uint8)
    Image.fromarray(out, 'RGBA').save(path, optimize=True)


def remap(src, xs, ys):
    return cv2.remap(src, xs.astype(np.float32), ys.astype(np.float32), cv2.INTER_LINEAR,
                     borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))


def geometry(a):
    m = a[..., 3] > 0.25
    rows, cols = np.nonzero(m.any(1))[0], np.nonzero(m.any(0))[0]
    widths = m.sum(1)
    hip = max(y for y in range(rows.min(), rows.max() + 1) if widths[y] >= 0.45 * widths.max())
    return dict(top=int(rows.min()), foot=int(rows.max()), left=int(cols.min()), right=int(cols.max()), hip=int(hip),
                cx=float(cols.min() + cols.max()) / 2)


def pad(a, g, l, r, t, b):
    h, w = a.shape[:2]
    out = np.zeros((h + t + b, w + l + r, 4), np.float32)
    out[t:t + h, l:l + w] = a
    g2 = dict(g)
    for k in ('top', 'foot', 'hip'):
        g2[k] = g[k] + t
    for k in ('left', 'right', 'cx'):
        g2[k] = g[k] + l
    return out, g2


def body_move(P, g, p, phi, lunge=0.0, nod=0.0, push=0.0):
    """one walk or bite frame of a walker: the body lifts (bob), tilts and lunges; the feet stay on the floor and the
    legs stretch, swing (front and back legs in turn) and push back"""
    Hp, Wp = P.shape[:2]
    yy, xx = np.mgrid[0:Hp, 0:Wp].astype(np.float32)
    hip, foot, cx = g['hip'], g['foot'], g['cx']
    dy = p['bob'] * abs(np.sin(phi)) if p['style'] != 'gallop' else 0.0
    # vertical: the body is drawn dy higher, the leg rows stretch to keep the feet where they are
    ys = np.where(yy < hip - dy, yy + dy, hip + (yy - (hip - dy)) * (foot - hip) / max(1.0, foot - hip + dy))
    ys = np.where(yy > foot, yy, ys)
    xs = xx - lunge * np.clip(1.0 - (ys - hip) / max(1.0, foot - hip), 0.0, 1.0)  # the feet stay, the body lunges
    # tilt (and the bite's nod) around the hip, fading out down the legs so they stay joined to the body
    th = np.radians(p['tilt'] * np.sin(phi) + nod)
    w = np.clip(1.0 - (ys - hip) / (0.6 * max(1.0, foot - hip)), 0.0, 1.0)
    ang = th * w
    dx, dyy = xs - cx, ys - hip
    xs, ys = cx + dx * np.cos(ang) + dyy * np.sin(ang), hip - dx * np.sin(ang) + dyy * np.cos(ang)
    # the legs swing: the front half and the back half in turn (like a bug's gait), more at the feet
    t = np.clip((ys - hip) / max(1.0, foot - hip), 0.0, 1.0)
    side = np.tanh((xx - cx) / 12.0)
    xs = xs - (p['leg'] * np.sin(phi) * side - push) * t
    return remap(P, xs, ys)


def gallop(P, g, p, phi, lunge=0.0, nod=0.0, push=0.0):
    """the squirrel bounds: it rises and lands, its nose going up and down, legs reaching out"""
    Hp, Wp = P.shape[:2]
    yy, xx = np.mgrid[0:Hp, 0:Wp].astype(np.float32)
    foot, cx = g['foot'], g['cx']
    cy = (g['top'] + foot) / 2.0
    lift = p['bob'] * abs(np.sin(phi))
    th = np.radians(p['tilt'] * np.cos(phi) + nod)
    sq = 1.0 - 0.06 * (1.0 - abs(np.sin(phi)))                      # a little squash when it lands
    ys, xs = yy + lift, xx - lunge
    dx, dyy = xs - cx, ys - cy
    xs, ys = cx + dx * np.cos(th) + dyy * np.sin(th), cy - dx * np.sin(th) + dyy * np.cos(th)
    ys = foot + (ys - foot) / sq
    xs = cx + (xs - cx) * (1.0 + 0.04 * (1.0 - abs(np.sin(phi))))
    t = np.clip((ys - g['hip']) / max(1.0, foot - g['hip']), 0.0, 1.0)
    xs = xs - (p['leg'] * np.cos(phi) * np.tanh((xx - cx) / 12.0) - push) * t
    return remap(P, xs, ys)


def wasp_layers(P, g, wing_at=(0.37, 0.58)):
    """the wings (the pale shapes above the body) and the rest, so the wings can beat"""
    Hp, Wp = P.shape[:2]
    yy, xx = np.mgrid[0:Hp, 0:Wp]
    base = g['top'] + int(wing_at[0] * (g['foot'] - g['top']))       # the wings join the body here
    wing = (yy < base) & (xx < g['left'] + int(wing_at[1] * (g['right'] - g['left'])))
    W_ = P * wing[..., None]
    B_ = P * (~wing)[..., None]
    return W_, B_, base


def fly_frame(P, g, p, phi, layers, lunge=0.0, nod=0.0):
    W_, B_, base = layers
    Hp, Wp = P.shape[:2]
    yy, xx = np.mgrid[0:Hp, 0:Wp].astype(np.float32)
    beat = 0.62 + 0.38 * np.cos(2 * phi)                             # two wing beats a cycle: a buzz
    wy = base + (yy - base) / max(0.2, beat)                         # the wings fold down towards their base
    wings = remap(W_, xx, np.where(yy <= base, wy, yy + 1e4))
    frame = B_ + wings * (1 - B_[..., 3:4])                          # the body over the wings' base
    frame = np.where(B_[..., 3:4] > 0, frame, wings + B_)
    # the whole wasp hovers up and down and darts forward to sting; the legs dangle
    lift = p['bob'] * np.sin(phi)
    th = np.radians(p['tilt'] * np.cos(phi) + nod)
    cx, cy = g['cx'], (g['top'] + g['foot']) / 2.0
    ys, xs = yy + lift, xx - lunge
    dx, dyy = xs - cx, ys - cy
    xs, ys = cx + dx * np.cos(th) + dyy * np.sin(th), cy - dx * np.sin(th) + dyy * np.cos(th)
    t = np.clip((ys - g['hip']) / max(1.0, g['foot'] - g['hip']), 0.0, 1.0)
    xs = xs - p['leg'] * np.sin(phi + 1.0) * t
    return remap(frame, xs, ys)


def death(P, g, p, seed, fall=0.0):
    """squash, flash, then pop into pieces that fly out, land on the floor (fall px below) and fade"""
    rng = np.random.default_rng(seed)
    h, w = P.shape[:2]
    m = P[..., 3] > 0.02
    ys, xs = np.nonzero(m)
    # pieces: a Voronoi split of the body around random points inside it
    pick = rng.choice(len(xs), p['pieces'], replace=False)
    sx, sy = xs[pick].astype(np.float32), ys[pick].astype(np.float32)
    yy, xx = np.mgrid[0:h, 0:w]
    lab = np.argmin((xx[..., None] - sx) ** 2 + (yy[..., None] - sy) ** 2, axis=-1)
    W2, H2 = int(w * 2.6), int(h * 1.9 + fall)
    ox, oy = (W2 - w) // 2, int(h * 0.9)                              # where the body sits in the frame
    ground = oy + g['foot'] + fall
    size = max(g['right'] - g['left'], g['foot'] - g['top'])
    ccx, ccy = g['cx'], (g['top'] + g['foot']) / 2.0
    pieces = []
    for k in range(p['pieces']):
        pm = (lab == k) & m
        if pm.sum() < 20:
            continue
        py, px = np.nonzero(pm)
        x0, x1, y0, y1 = px.min(), px.max() + 1, py.min(), py.max() + 1
        img = P[y0:y1, x0:x1] * pm[y0:y1, x0:x1, None]
        cxk, cyk = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        d = np.array([cxk - ccx, cyk - ccy - 0.25 * size])
        d = d / (np.linalg.norm(d) + 1e-3)
        v = d * size * rng.uniform(0.075, 0.11) + np.array([rng.uniform(-0.01, 0.01) * size, -0.07 * size])
        pieces.append(dict(img=img, x=ox + cxk, y=oy + cyk, vx=v[0], vy=v[1], r=0.0, vr=rng.uniform(-14, 14),
                           half=(y1 - y0) / 2.0, landed=False))
    g_px = 0.018 * size
    frames = []
    land_frame = DF
    for f in range(DF):
        fr = np.zeros((H2, W2, 4), np.float32)
        if f < 2:                                                     # the squash and the white flash
            sq = (1.12, 0.86) if f == 0 else (1.06, 0.93)
            M = np.float32([[sq[0], 0, ox + ccx - sq[0] * ccx], [0, sq[1], oy + g['foot'] - sq[1] * g['foot']]])
            body = cv2.warpAffine(P, M, (W2, H2), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
            if f == 0:
                body[..., :3] = body[..., :3] * 0.4 + 0.6 * body[..., 3:4]
            fr = body
        else:
            fade = 1.0 if f < 15 else max(0.0, 1.0 - (f - 15) / 6.5)
            for pc in pieces:
                if f > 2:
                    pc['vy'] += g_px
                    pc['x'] += pc['vx']; pc['y'] += pc['vy']; pc['r'] += pc['vr']
                    if pc['y'] + pc['half'] * 0.7 >= ground and pc['vy'] > 0:
                        pc['y'] = ground - pc['half'] * 0.7
                        if not pc['landed']:
                            pc['landed'] = True; land_frame = min(land_frame, f)
                            pc['vy'] *= -0.25; pc['vx'] *= 0.5; pc['vr'] *= 0.4
                        else:
                            pc['vy'] = 0.0; pc['vx'] *= 0.6; pc['vr'] *= 0.5
                ih, iw = pc['img'].shape[:2]
                M = cv2.getRotationMatrix2D((iw / 2.0, ih / 2.0), pc['r'], 1.0)
                M[0, 2] += pc['x'] - iw / 2.0
                M[1, 2] += pc['y'] - ih / 2.0
                piece = cv2.warpAffine(pc['img'], M, (W2, H2), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0)) * fade
                fr = piece + fr * (1.0 - piece[..., 3:4])
        frames.append(fr)
    return frames, dict(center_x=round(ox + ccx, 1), ground_y=round(oy + g['foot'], 1), floor_y=round(ground, 1),
                        size=[W2, H2], splash_frame=int(min(land_frame, 8)) if fall else 1)


def make(name, p):
    a = load(name, p.get('src'))
    g = geometry(a)
    h, w = a.shape[:2]
    P, gp = pad(a, g, int(0.3 * w), int(0.3 * w), int(0.3 * h), 8)
    phis = [2 * np.pi * i / NF for i in range(NF)]
    if p['style'] == 'fly':
        layers = wasp_layers(P, gp, p.get('wing', (0.37, 0.58)))
        walk = [fly_frame(P, gp, p, ph, layers) for ph in phis]
        bite = [fly_frame(P, gp, p, ph, layers, lunge=p['lunge'] * np.sin(np.pi * i / NF) ** 1.5,
                          nod=-14 * np.sin(np.pi * i / NF) ** 1.5) for i, ph in enumerate(phis)]
    else:
        move = gallop if p['style'] == 'gallop' else body_move
        walk = [move(P, gp, p, ph) for ph in phis]
        bite = []
        for i in range(NF):
            u = np.sin(np.pi * i / NF) ** 1.5                        # 0 -> 1 on frame 4 -> 0
            bite.append(move(P, gp, dict(p, bob=p['bob'] * 0.4, leg=0, tilt=0), 0.0, lunge=p['lunge'] * u,
                             nod=-7 * u, push=p['leg'] * 0.8 * u))
    os.makedirs(OUT, exist_ok=True)
    wn = 'fly' if p['style'] == 'fly' else 'walk'
    an = 'sting' if p['style'] == 'fly' else 'bite'
    save(walk, OUT + f'{name}_{wn}.png')
    save(bite, OUT + f'{name}_{an}.png')
    on_screen = p['h'] / float(g['foot'] - g['top'] + 1)
    fall = FALL_ON_SCREEN / on_screen if p['style'] == 'fly' else 0.0
    dfiles, dmeta = [], None
    for v in range(2):
        frames, dmeta = death(P, gp, p, seed=101 * v + len(name), fall=fall)
        fn = f'{name}_death_{v}.png'
        save(frames, OUT + fn)
        dfiles.append(fn)
    Hp, Wp = P.shape[:2]
    return dict(on_screen=round(on_screen, 4), height_on_screen=p['h'], frame_size=[Wp, Hp], style=p['style'],
                walk=dict(file=f'{name}_{wn}.png', frames=NF, fps=p['fps'], loop=True),
                attack=dict(file=f'{name}_{an}.png', frames=NF, fps=12, hit_frame=4),
                feet_y=gp['foot'], center_x=round(gp['cx'], 1),
                death=dict(files=dfiles, frames=DF, fps=DFPS, **dmeta),
                fly_height_on_screen=FALL_ON_SCREEN if p['style'] == 'fly' else 0)


if __name__ == '__main__':
    which = sys.argv[1] if len(sys.argv) > 1 else 'nov29'
    units, folder, jname = SETS[which]
    OUT = f'/home/claude/squished_assets/anim_export/{folder}/'
    meta = {n: make(n, p) for n, p in units.items()}
    json.dump(meta, open(OUT + jname, 'w'), indent=1)
    for n, m in meta.items():
        print(n, m['on_screen'], m['frame_size'], m['death']['size'], 'splash frame', m['death']['splash_frame'])
