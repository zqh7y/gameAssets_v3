"""One phone-shaped GIF: every fruit is eaten bite by bite by an ant (12 fps).
The ant's mandibles shut on frame 4 of its 8-frame bite loop; the fruit's eaten strip takes a
bite on frames 4, 12 and 20 and is swallowed from frame 28. Between bites the ant steps in so
its mouth reaches the new edge."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

A = '/home/claude/squished_assets/anim/'
DIRT = '/home/claude/squished_assets/bush_set/dirt_texture.png'
OUT = '/home/claude/squished_assets/ants_eating_fruits.gif'
FPS = 24
EAT = 32
PAUSE = 24
SC = 0.42
W, H = 720, 1170
pairs = [('ant_small', 'cherry'), ('ant_small', 'malina_mini'),
         ('ant_fast', 'grape'), ('ant_fast', 'malina'),
         ('ant_strong', 'tomato'), ('ant_strong', 'potato'),
         ('ant_queen', 'avocado'), ('ant_small', 'avocado_pit')]
NAMES = {'malina_mini': 'mini malina', 'avocado_pit': 'avocado pit'}


def load(key, kind, n):
    fr = [Image.open(f'{A}{key}_{kind}_{i}.png').convert('RGBA') for i in range(n)]
    fr = [f.resize((int(round(f.width * SC)), int(round(f.height * SC))), Image.LANCZOS) for f in fr]
    out = []
    for f in fr:
        a = np.asarray(f).copy()
        a[a[..., 3] < 10] = 0
        out.append(Image.fromarray(a, 'RGBA'))
    return out


def alpha(img):
    return np.asarray(img)[..., 3] > 40


def ground_y(img):
    return np.where(alpha(img).any(1))[0].max()


def mouth_tip(bite4):
    """frontmost point of the jaw at the chomp: rightmost pixel in the lower part of the head"""
    a = alpha(bite4)
    rows = np.where(a.any(1))[0]
    top, bot = rows.min(), rows.max()
    best = None
    for y in range(int(top + 0.42 * (bot - top)), int(top + 0.80 * (bot - top))):
        xs = np.where(a[y])[0]
        if len(xs) and (best is None or xs.max() > best[0]):
            best = (xs.max(), y)
    return best


def left_edge(img, y, band=4):
    a = alpha(img)
    for r in range(0, 60):                              # nearest rows that hold body
        for yy in (y + r, y - r):
            ys = slice(max(0, yy - band), yy + band + 1)
            cols = np.where(a[ys].any(0))[0]
            if len(cols):
                return cols.min()
    return np.where(a.any(0))[0].min()


# floor
dirt = np.asarray(Image.open(DIRT).convert('RGB')).astype(float)
dirt = np.array([216.0, 184.0, 144.0]) + (dirt - dirt.reshape(-1, 3).mean(0)) * 0.9
big = np.concatenate([dirt, dirt[::-1]], 0)[:H, :W]
T = 59.55
yy, xx = np.mgrid[0:H, 0:W]
par = ((np.floor(yy / T) + np.floor(xx / T)) % 2)[..., None]
floor = Image.fromarray(np.clip(big * np.where(par == 0, 1.0, 0.965), 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8))
d = ImageDraw.Draw(floor)
ft = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 30)
fl = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 17)
ink = (58, 40, 24)
title = 'Squished Battler - ants eating'
d.text(((W - d.textlength(title, font=ft)) / 2, 12), title, fill=ink, font=ft)

scenes = []
labels = Image.new('RGBA', (W, H), (0, 0, 0, 0))
labels_draw = ImageDraw.Draw(labels)
cell_w, top, cell_h = W / 2, 60, 272
for idx, (ant, fruit) in enumerate(pairs):
    col, row = idx % 2, idx // 2
    gx0 = col * cell_w
    gy = top + row * cell_h + 215
    bite = load(ant, 'bite', 8)
    eaten = load(fruit, 'eaten', EAT)
    a_ground = ground_y(bite[0])
    f_ground = ground_y(eaten[0])
    tip_x, tip_y = mouth_tip(bite[4])
    tip_h = a_ground - tip_y                           # mouth height above the ground at the chomp
    # fruit placement: canvas left x so the scene is centred in its cell
    fw = eaten[0].width
    fy = gy - f_ground
    # edges the mouth must reach at each chomp (stages 0, 1, 2, 3 seen just before the bite)
    edges = []
    for chomp in (3, 11, 19, 27):
        e = left_edge(eaten[chomp], f_ground - tip_h)
        edges.append(e)
    overlap = 7
    # ant x for each chomp, relative to the fruit canvas x
    rel = [e + overlap - tip_x for e in edges]
    a_w = bite[0].width
    span = (fw - rel[0]) if rel[0] < 0 else max(fw, rel[0] + a_w)
    scene_left = min(0, rel[0])
    total = max(fw, rel[-1] + a_w) - scene_left
    fx = gx0 + (cell_w - (fw - scene_left)) / 2 - scene_left + 0.10 * a_w
    names = NAMES.get(fruit, fruit)
    label = f"{ant.replace('ant_', '').capitalize()} ant eats {names}".replace('Queen ant', 'Queen')
    lx, ly, tw = gx0 + (cell_w - d.textlength(label, font=fl)) / 2, gy + 24, d.textlength(label, font=fl)
    labels_draw.rounded_rectangle([lx - 10, ly - 3, lx + tw + 10, ly + 24], radius=12, fill=(240, 220, 186, 222))
    labels_draw.text((lx, ly), label, fill=ink + (255,), font=fl)
    var = (idx * 3 + 1) % 8                            # a different splash in every scene
    strip = Image.open(f'/home/claude/squished_assets/marks/{fruit}_splash_{var}_anim.png').convert('RGBA')
    nfp = 14
    mw = strip.width // nfp
    paint = [strip.crop((i * mw, 0, (i + 1) * mw, strip.height)) for i in range(nfp)]
    paint = [p.resize((int(round(p.width * SC)), int(round(p.height * SC))), Image.LANCZOS) for p in paint]
    turn = (37, -64, 122, 15, -150, 83, -18, 171)[idx % 8]  # and turned a different way
    paint = [p.rotate(turn, resample=Image.BICUBIC, expand=True) for p in paint]
    # floor splash centred under the fruit, around its feet
    mx = fx + fw / 2 - paint[0].width / 2
    my = gy - paint[0].height * 0.55
    scenes.append(dict(bite=bite, eaten=eaten, fx=fx, fy=fy, ay=gy - a_ground, rel=rel, paint=paint, mx=mx, my=my))


def ant_x(rel, k):
    """ant x (relative to the fruit) at frame k: holds at each chomp position, steps in between"""
    chomps = [4, 12, 20, 28]
    if k <= 4:
        return rel[0]
    for i in range(3):
        c0, c1 = chomps[i], chomps[i + 1]
        if c0 < k <= c1:
            s0, s1 = c0 + 2, c1 - 3                    # step in after the tear, before the next lunge
            u = np.clip((k - s0) / max(1, s1 - s0), 0, 1)
            u = u * u * (3 - 2 * u)
            return rel[i] + (rel[i + 1] - rel[i]) * u
    return rel[3]


frames = []
SPLASH_AT = 2 * 29                                     # GIF frame: the fruit is almost swallowed
for g in range(2 * EAT + PAUSE):
    k = g // 2                                         # 12-fps character frame
    img = floor.copy().convert('RGBA')
    for s in scenes:                                   # splashes first: they are on the floor
        if g >= SPLASH_AT:
            pf = s['paint'][min(g - SPLASH_AT, len(s['paint']) - 1)]
            img.alpha_composite(pf, (int(round(s['mx'])), int(round(s['my']))))
    for s in scenes:
        if k < EAT:
            f = s['eaten'][k]
            img.alpha_composite(f, (int(round(s['fx'])), int(round(s['fy']))))
            a = s['bite'][k % 8]
        else:
            a = s['bite'][0]
        x = s['fx'] + ant_x(s['rel'], min(k, EAT - 1))
        img.alpha_composite(a, (int(round(x)), int(round(s['ay']))))
    img.alpha_composite(labels)
    frames.append(img.convert('RGB'))

# palette: characters and floor quantised separately
tiles = []
for s in scenes:
    tiles += s['bite'][::2] + s['eaten'][::3]
    for pf in s['paint'][::2] + s['paint'][-1:]:
        x0, y0 = int(round(s['mx'])), int(round(s['my']))
        base = floor.convert('RGBA').crop((x0, y0, x0 + pf.width, y0 + pf.height))
        base.alpha_composite(pf)
        keep = np.asarray(pf)[..., 3] > 100
        arr = np.asarray(base).copy(); arr[~keep] = (128, 128, 128, 255)
        tiles.append(Image.fromarray(arr, 'RGBA'))
sw = 1400
x, y, rh, pos = 0, 0, 0, []
for f in tiles:
    if x + f.width > sw:
        x, y, rh = 0, y + rh, 0
    pos.append((f, x, y))
    x += f.width
    rh = max(rh, f.height)
sprites = Image.new('RGB', (sw, y + rh), (128, 128, 128))
for f, x, y in pos:
    sprites.paste(f.convert('RGB'), (x, y), f)
palA = sprites.quantize(colors=168, method=Image.Quantize.MEDIANCUT, kmeans=4).getpalette()[:168 * 3]
palB = floor.convert('RGB').quantize(colors=85, method=Image.Quantize.MEDIANCUT, kmeans=4).getpalette()[:85 * 3]
pal = Image.new('P', (1, 1))
pal.putpalette(palA + [255, 255, 255, 12, 12, 12] + palB + [255, 0, 255])
q = [np.asarray(f.quantize(palette=pal, dither=Image.Dither.NONE)).copy() for f in frames]
out = [Image.fromarray(q[0], 'P')]
for k in range(1, len(q)):
    a = q[k].copy()
    a[q[k] == q[k - 1]] = 255
    out.append(Image.fromarray(a, 'P'))
for o in out:
    o.putpalette(pal.getpalette())
out[0].save(OUT, save_all=True, append_images=out[1:], duration=[42 if i % 3 else 41 for i in range(len(out))], loop=0,
            optimize=False, transparency=255, disposal=1)
print('saved', OUT, len(out), 'frames', [(round(r, 1) for r in s['rel']) and [round(v, 1) for v in s['rel']] for s in scenes])
