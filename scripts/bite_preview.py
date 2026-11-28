"""One phone-shaped GIF: each ant bites a fruit and the fruit gets eaten (12 fps loop)."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

A = '/home/claude/squished_assets/anim/'
DIRT = '/home/claude/squished_assets/bush_set/dirt_texture.png'
OUT = '/home/claude/squished_assets/ants_eating_fruits.gif'
FPS = 12
NFR = 22
SC = 0.42
W, H = 720, 1170
scenes = [('ant_small', 'cherry'), ('ant_small', 'malina_mini'),
          ('ant_fast', 'grape'), ('ant_fast', 'malina'),
          ('ant_strong', 'tomato'), ('ant_strong', 'avocado'),
          ('ant_queen', 'potato'), ('ant_queen', 'avocado_pit')]
ANT_SCHEDULE = [0, 0, 0, 1, 2, 3, 4, 5, 6, 7] + [0] * 12        # bite once per loop
EAT_START = 6                                                     # fruit is hit on the chomp


def load_frames(key, kind, n):
    fr = [Image.open(f'{A}{key}_{kind}_{i}.png').convert('RGBA') for i in range(n)]
    return [f.resize((int(round(f.width * SC)), int(round(f.height * SC))), Image.LANCZOS) for f in fr]


def bbox(img):
    a = np.asarray(img)[..., 3] > 20
    ys, xs = np.where(a)
    return xs.min(), ys.min(), xs.max(), ys.max()


def ground_of(img):
    return bbox(img)[3]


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

placed = []
cell_w, cell_h, top = W / 2, 272, 60
for idx, (ant, fruit) in enumerate(scenes):
    col, row = idx % 2, idx // 2
    gx0 = col * cell_w
    gy = top + row * cell_h + 215                       # floor line of this scene
    bite = load_frames(ant, 'bite', 8)
    pit = fruit == 'avocado_pit'
    idle = load_frames(fruit, 'roll' if pit else 'walk', 12 if pit else 8)
    eaten = load_frames(fruit, 'eaten', 10)
    # where the ant's mouth reaches at the chomp, and the fruit's left edge
    tip = bbox(bite[4])[2]
    ag = ground_of(bite[0])
    fb = bbox(idle[0])
    fg = fb[3]
    fruit_w = fb[2] - fb[0]
    ant_w = bbox(bite[0])[2] - bbox(bite[0])[0]
    total = (tip - bbox(bite[0])[0]) + fruit_w - 6
    ax = gx0 + (cell_w - total) / 2 - bbox(bite[0])[0]
    fx_left = ax + tip - 6                              # fruit's left edge sits just inside the chomp
    # fruit frames are centred: fruit body centre = left edge + width / 2
    fcx = fx_left + fruit_w / 2
    eb = bbox(eaten[0])
    placed.append(dict(bite=bite, idle=idle, eaten=eaten, ax=ax, ay=gy - ag, fcx=fcx, gy=gy, pit=pit))
    names = {'malina_mini': 'mini malina', 'avocado_pit': 'avocado pit'}
    label = f"{ant.replace('ant_', '').capitalize()} ant eats {names.get(fruit, fruit)}".replace('Queen ant', 'Queen')
    d.text((gx0 + (cell_w - d.textlength(label, font=fl)) / 2, gy + 14), label, fill=ink, font=fl)

frames = []
for k in range(NFR):
    img = floor.copy().convert('RGBA')
    for p in placed:
        # fruit: idle until hit, then the eaten frames, then nothing
        if k < EAT_START:
            f = p['idle'][0 if p['pit'] else k % len(p['idle'])]
        elif k - EAT_START < len(p['eaten']):
            f = p['eaten'][k - EAT_START]
        else:
            f = None
        if f is not None:
            # centre the frame on the fruit's centre, bottom of the drawing on the floor line
            fx = p['fcx'] - f.width / 2
            if k < EAT_START:
                fy = p['gy'] - bbox(p['idle'][0])[3]
            else:
                fy = p['gy'] - bbox(p['eaten'][0])[3]
            img.alpha_composite(f, (int(round(fx)), int(round(fy))))
        a = p['bite'][ANT_SCHEDULE[k % len(ANT_SCHEDULE)]]
        img.alpha_composite(a, (int(round(p['ax'])), int(round(p['ay']))))
    frames.append(img.convert('RGB'))

# palette: characters and floor get separate colour budgets
tiles = []
for p in placed:
    tiles += p['bite'][::2] + p['idle'][::4] + p['eaten'][::2]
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
# frames after the first store only the pixels that changed (index 255 = transparent)
out = [Image.fromarray(q[0], 'P')]
for k in range(1, len(q)):
    a = q[k].copy()
    a[q[k] == q[k - 1]] = 255
    out.append(Image.fromarray(a, 'P'))
for o in out:
    o.putpalette(pal.getpalette())
out[0].save(OUT, save_all=True, append_images=out[1:], duration=round(1000 / FPS), loop=0,
            optimize=False, transparency=255, disposal=1)
# check: what a viewer shows must equal the quantised frames
g = Image.open(OUT)
ref = [np.asarray(Image.fromarray(x, 'P').convert('RGB')) for x in [q[0]]]
palarr = np.array(pal.getpalette()[:256 * 3]).reshape(-1, 3)
bad = 0
for k in range(g.n_frames):
    g.seek(k)
for k in range(len(q)):
    pass
print('saved', OUT, len(out))
