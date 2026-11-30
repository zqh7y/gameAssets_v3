"""Three ways for an ant to die when it is shot, drawn from the Gemini ant-death sheet (same ant art):

ko      knocked back into the air, flips onto its back, lands legs-up with X eyes, dizzy stars circle, the legs
        twitch, then it pops in a poof with stars flying out
ghost   a white poof hides it, and its little ghost (X eyes, wavy tail) floats up and fades away
pieces  it pops apart: head, body parts and legs fly out spinning with juice drops, bounce on the floor and fade

All of them leave the ant's juice splash on the floor (the approved splash), starting at SPLASH_AT[style].
Frames are at 24 fps. The ant is drawn facing left (walking toward the fruits); mirror for the other side."""
import os
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

D = '/home/claude/squished_assets/weapons/fx/antdeath/'
WALK = '/home/claude/squished_assets/anim_export/ant_{}_walk.png'
ART_TO_WALK = 219.0 / 349.0          # Gemini death art -> the walking ant's size (body length 219 px vs 349 px)
LENGTH = {'ko': 22, 'ghost': 20, 'pieces': 22}
SPLASH_AT = {'ko': 17, 'ghost': 1, 'pieces': 1}
# every ant type has its own pieces (head, thorax, abdomen, legs) from its own Gemini sheet; the poof, drops and
# stars are shared. k turns the sheet's pixels into the walk strip's pixels; size is the ant's length vs the small ant.
KINDS = ('small', 'fast')          # the strong ant and the queen were dropped (Nov 2026): squished_assets/unused/
PIECE_SCALE = {('queen', 'piece_abdomen'): 1.12}
EXTRA = {'queen': [('piece_crown', (-0.30, -0.45))]}      # extra pieces: the queen's crown pops off
_cache, _kind = {}, {}


def body_len(img):
    a = np.asarray(img.convert('RGBA'))[..., 3] > 128
    core = ndi.binary_opening(a, iterations=max(2, int(img.width * 0.03)))
    xs = np.where(core.any(0))[0]
    return float(xs.max() - xs.min() + 1)


NEW_KINDS = {'mouse': 'mouse_run.png', 'butterfly': 'butterfly_fly.png'}     # the other enemies, rigged at their own art size
FLYERS = ('butterfly',)
GRAVITY = {'mouse': 1.7}     # the mouse is tall: its pieces fall harder so they land before they fade
NEW_DIR = '/home/claude/squished_assets/enemies/{}/death/'


def in_use_or_unused(path):
    """the mouse (Nov 29) and the butterfly (Nov 30) were dropped: their files moved to squished_assets/unused/"""
    if not os.path.exists(path):
        alt = path.replace('/squished_assets/', '/squished_assets/unused/')
        if os.path.exists(alt):
            return alt
    return path


def walk_frame(kind, i=0):
    path = WALK.format(kind) if kind not in NEW_KINDS else '/home/claude/squished_assets/anim_export/' + NEW_KINDS[kind]
    path = in_use_or_unused(path)
    w = Image.open(path).convert('RGBA')
    fw = w.width // 8
    return w.crop((i * fw, 0, (i + 1) * fw, w.height))


def kind_info(kind):
    if kind not in _kind:
        walk = body_len(walk_frame(kind))
        if kind == 'small':
            k, folder = ART_TO_WALK, D
        elif kind in NEW_KINDS:
            k, folder = 1.0, in_use_or_unused(NEW_DIR.format(kind))  # their strips are at the parts' own size
        else:
            folder = D[:-1] + '_' + kind + '/'
            k = walk / body_len(Image.open(folder + 'whole_x.png'))
        _kind[kind] = dict(dir=folder, k=k, size=walk / body_len(walk_frame('small')))
    return _kind[kind]


def art(name, scale, flip=True, kind='small'):
    key = (name, round(scale, 4), flip, kind)
    if key not in _cache:
        info = kind_info(kind if name.startswith('piece_') else 'small')
        im = Image.open(info['dir'] + name + '.png').convert('RGBA')
        if flip:
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
        k = scale * info['k'] * PIECE_SCALE.get((kind, name), 1.0)
        _cache[key] = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.LANCZOS)
    return _cache[key]


def body_box(walk_img):
    """centre and size of the ant's thick body (legs and antennae left out) in a walk frame"""
    a = np.asarray(walk_img)[..., 3] > 128
    core = ndi.binary_opening(a, iterations=max(2, int(walk_img.width * 0.03)))
    ys, xs = np.where(core)
    return (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2, xs.max() - xs.min(), ys.max() - ys.min()


def start(style, rng, scale, kind='small', extra=()):
    """random parts of one death, decided once; extra = more pieces of this kind (a crown) as (name, offset)"""
    st = dict(style=style, kind=kind)
    size = kind_info(kind)['size']
    if style == 'pieces' and kind == 'mouse':
        parts = [('piece_head', (-0.26, -0.10), (-11.0, -20.0), -24), ('piece_body', (0.10, 0.02), (4.0, -15.0), 16),
                 ('piece_tail', (0.48, 0.12), (13.0, -18.0), 34)]
        for j in range(4):
            parts.append((f'piece_leg_{j}', (rng.uniform(-0.25, 0.25), rng.uniform(0.25, 0.4)),
                          (rng.uniform(-12, 12), rng.uniform(-22, -10)), rng.choice([-1, 1]) * rng.uniform(25, 40)))
        for j in range(6):
            parts.append((f'piece_drop_{j}', (rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.1)),
                          (rng.uniform(-13, 13), rng.uniform(-24, -12)), 0))
        extra = ()
    elif style == 'pieces' and kind == 'butterfly':
        # the head and body drop; the two wing pairs float down slowly, rocking like falling leaves
        parts = [('piece_head', (-0.22, -0.12), (-8.0, -16.0), -20), ('piece_body', (0.05, 0.12), (4.0, -12.0), 14),
                 ('piece_wings_near', (0.15, -0.25), (6.0, -14.0), 0), ('piece_wings_far', (0.25, -0.30), (-5.0, -12.0), 0)]
        for j in range(6):
            parts.append((f'piece_drop_{j}', (rng.uniform(-0.15, 0.15), rng.uniform(-0.1, 0.1)),
                          (rng.uniform(-12, 12), rng.uniform(-20, -10)), 0))
        extra = ()
    if style == 'pieces' and kind in NEW_KINDS:
        pass
    elif style == 'pieces':
        # speeds in px per frame and gravity for an ant at scale 1; they shrink with the ant
        parts = [('piece_head', (-0.30, -0.05), (-14.0, -24.0), -28), ('piece_thorax', (0.0, 0.02), (3.0, -20.0), 18),
                 ('piece_abdomen', (0.30, -0.02), (16.0, -18.0), 24)]
        for j in range(6):
            parts.append((f'piece_leg_{j}', (rng.uniform(-0.15, 0.15), rng.uniform(0.1, 0.3)),
                          (rng.uniform(-17, 17), rng.uniform(-27, -12)), rng.choice([-1, 1]) * rng.uniform(25, 45)))
        for name, off in extra:
            parts.append((name, off, (rng.uniform(-6, 6), rng.uniform(-34, -28)), rng.choice([-1, 1]) * rng.uniform(20, 30)))
        for j in range(6):
            parts.append((f'drop_{j}', (rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.1)),
                          (rng.uniform(-15, 15), rng.uniform(-28, -14)), 0))
    if style == 'pieces':
        sz = scale * size
        st['parts'] = [dict(name=n, off=np.array(o), v=np.array(v) * sz, spin=s, ang=0.0,
                            bounced=False, rest=False, gy=rng.uniform(-8, 14) * sz,
                            float='wings' in n, ph=rng.uniform(0, 2 * np.pi) if 'wings' in n else 0.0)
                       for n, o, v, s in parts]
    if style in ('ko',):
        st['stars'] = rng.uniform(0, 2 * np.pi)
    st['star_v'] = [np.array([np.cos(t), -abs(np.sin(t)) - 0.4]) * rng.uniform(7, 10) for t in rng.uniform(0, np.pi, 3)]
    return st


def draw(put, im, st, age, x, ground, walk_img, scale, floor=None):
    """draw death frame `age` of one ant whose walk sprite (facing left) stands at x on ground; returns the x
    where its splash should be. floor: where falling pieces land, if lower than ground (a butterfly in the air)"""
    floor = ground if floor is None else floor
    style = st['style']
    cx, cy, bl, bh = body_box(walk_img)
    ab = np.where((np.asarray(walk_img)[..., 3] > 40).any(1))[0].max()    # the feet row, which stands on the ground
    wx0 = x - walk_img.width / 2
    bc = np.array([wx0 + cx, ground - ab + cy])                            # body centre on screen
    anchor = (cx / walk_img.width, cy / walk_img.height)

    def squashed(sy, sx):                                                    # the ant flattened, feet on the ground
        img = walk_img.resize((max(1, int(walk_img.width * sx)), max(1, int(walk_img.height * sy))), Image.LANCZOS)
        put(im, img, x, ground - ab * sy + img.height / 2, 0, 1.0)
    if style == 'ko':
        T = 5                                                               # frames in the air
        if age < T:
            t = (age + 1) / T
            dx = 30 * scale * t
            dy = -60 * scale * 4 * t * (1 - t)
            ang = -175 * t                                                  # head goes up and over backwards
            put(im, walk_img, bc[0] + dx, bc[1] + dy, ang, 1.0, anchor=anchor)
            return x + 30 * scale
        land = bc + np.array([30 * scale, 0.0])
        body = art('dead_back', scale, flip=False)
        k = age - T
        if k < 12:
            sy, sx, rot = 1.0, 1.0, 0.0
            if k == 0:
                sy, sx = 0.78, 1.12
            elif k == 1:
                sy, sx = 1.08, 0.96
            elif k >= 3:                                                    # legs twitch
                ph = (k - 3) % 4
                rot = [3.0, -2.0, 2.0, -1.0][ph]
                sy = [0.97, 1.02, 0.99, 1.0][ph]
            img = body.resize((max(1, int(body.width * sx)), max(1, int(body.height * sy))), Image.LANCZOS)
            # lying on its back: its rounded back rests on the ground
            put(im, img, land[0], ground + 4 * scale - img.height / 2, rot, 1.0)
            if k >= 2:                                                      # dizzy stars circling above
                for j in range(3):
                    a_ = st['stars'] + (k - 2) * 0.55 + j * 2 * np.pi / 3
                    sp = np.array([np.cos(a_) * 0.32 * body.width, np.sin(a_) * 0.09 * body.width])
                    put(im, art(f'star_{j}', scale * 0.75), land[0] + sp[0], ground - body.height * 1.1 + sp[1],
                        (k * 25) % 360, 1.0)
            return land[0]
        k2 = k - 12                                                          # poof
        if k2 == 0:
            put(im, body, land[0], ground + 4 * scale - body.height / 2, 0, 1.0)
        pf = art('poof', scale * 0.95)
        if k2 < 6:                                                           # the poof pops, then shrinks away white
            sc = [0.6, 1.15, 1.1, 0.95, 0.72, 0.45][k2]
            put(im, pf, land[0], ground - body.height * 0.55, 0, sc, alpha=[1.0, 1.0, 0.95, 0.85, 0.7, 0.5][k2])
        for j, v in enumerate(st['star_v']):
            p = np.array([land[0], ground - body.height * 0.6]) + v * scale * (k2 + 1) + np.array([0, 0.9 * (k2 + 1) ** 2]) * scale
            put(im, art(f'star_{j}', scale * 0.5), p[0], p[1], k2 * 40, 1.0, alpha=max(0.0, 1 - k2 / 5))
        return land[0]
    if style == 'ghost':
        if age == 0:
            squashed(0.72, 1.1)
            return x
        pf = art('poof', scale * 0.8)
        k = age - 1
        if k < 6:
            sc = [0.6, 1.0, 1.1, 1.12, 1.14, 1.15][k]
            put(im, pf, bc[0], bc[1] + 6 * scale, 0, sc, alpha=max(0.0, 1.0 - max(0, k - 1) * 0.22))
        g = art('ghost', scale * 0.95)
        if k >= 1:
            t = (k - 1) / (LENGTH['ghost'] - 3)
            rise = 260 * scale * (1 - (1 - t) ** 2)
            sway = 10 * scale * np.sin(t * 2 * np.pi * 1.3)
            a = min(1.0, (k - 1) / 2.0) * (1.0 if t < 0.6 else max(0.0, 1 - (t - 0.6) / 0.4)) * 0.95
            put(im, g, bc[0] + sway, bc[1] - rise, sway * 0.4, 0.85 + 0.15 * t, alpha=a)
        return x
    if style == 'pieces':
        if age == 0:
            if st.get('kind') in FLYERS:                             # hit in the air: it pinches together
                put(im, walk_img, bc[0], bc[1], 0, 0.86, anchor=anchor)
            else:
                squashed(0.8, 1.08)
            return x
        k = age - 1
        kind = st.get('kind', 'small')
        size = kind_info(kind)['size']
        fade = 1.0 if k < 13 else max(0.0, 1 - (k - 13) / 6)

        def poof():
            if k < 4:      # frame 1: a big white poof hides the burst; then the pieces fly out over it as it clears
                put(im, art('poof', scale * 1.6 * size), bc[0], bc[1] + 4 * scale * size, 0,
                    [0.9, 1.05, 1.1, 1.12][k], alpha=[1.0, 0.9, 0.6, 0.3][k])
        if k >= 1:
            poof()
        for p in st['parts']:
            if 'pos' not in p:
                p['pos'] = bc + 0.6 * p['off'] * np.array([bl, bh])        # they burst out of the poof
            if p.get('float'):                                        # a wing: drifts down slowly and rocks
                p['v'] = p['v'] * 0.80 + np.array([0.0, 0.55 * scale * size])
                p['pos'] = p['pos'] + p['v'] + np.array([2.2 * scale * size * np.sin(0.55 * k + p['ph']), 0.0])
                p['ang'] = 24.0 * np.sin(0.55 * k + p['ph'] + 0.8)
                p['rest'] = p['pos'][1] >= floor + p['gy']
            elif not p['rest']:
                p['v'] = p['v'] + np.array([0.0, 3.8 * scale * size * GRAVITY.get(kind, 1.0)])   # gravity
                p['pos'] = p['pos'] + p['v']
                p['ang'] += p['spin']
                gy = floor + p['gy']
                if p['pos'][1] >= gy and p['v'][1] > 0:
                    p['pos'][1] = gy
                    if not p['bounced']:
                        p['v'] = np.array([p['v'][0] * 0.5, -p['v'][1] * 0.3])
                        p['spin'] *= 0.4
                        p['bounced'] = True
                    else:
                        p['rest'] = True
            nm = p['name']
            sc_ = scale if (nm.startswith('piece_') or kind in NEW_KINDS) else scale * size ** 0.6
            put(im, art(nm, sc_, kind=kind), p['pos'][0], p['pos'][1], p['ang'], 1.0, alpha=fade)
        if k == 0:
            poof()
        return x
    return x
