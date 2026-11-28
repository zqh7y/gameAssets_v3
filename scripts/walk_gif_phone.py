"""One phone-shaped GIF with every brawler walking on the dirt floor (12 fps, 4 s loop)."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

A = '/home/claude/squished_assets/anim/'
DIRT = '/home/claude/squished_assets/bush_set/dirt_texture.png'
OUT = '/home/claude/squished_assets/brawlers_walking.gif'
FPS = 12
NFR = 24                 # 2 s loop
W, H = 720, 1180
SC = 0.56

# key, label, kind, frames, animation frames per GIF frame
rows = [
    [('cherry', 'Cherry', 'walk', 8, 1), ('grape', 'Grape', 'walk', 8, 1), ('malina', 'Malina', 'walk', 8, 1)],
    [('malina_mini', 'Mini malina', 'walk', 8, 1), ('tomato', 'Tomato', 'walk', 8, 1), ('potato', 'Potato', 'walk', 8, 1)],
    [('avocado', 'Avocado', 'walk', 8, 1), ('avocado_pit', 'Avocado pit', 'roll', 12, 1)],
    [('ant_small', 'Small ant', 'walk', 8, 1), ('ant_fast', 'Fast ant', 'walk', 8, 2)],
    [('ant_strong', 'Strong ant', 'walk', 8, 2 / 3), ('ant_queen', 'Queen', 'walk', 8, 2 / 3)],
]
row_base = [250, 500, 745, 925, 1120]     # ground line of each row


def load(key, kind, n):
    fr = [Image.open(f'{A}{key}_{kind}_{i}.png').convert('RGBA') for i in range(n)]
    fr = [f.resize((int(f.width * SC), int(f.height * SC)), Image.LANCZOS) for f in fr]
    al = np.zeros((fr[0].height, fr[0].width), bool)
    for f in fr:
        al |= np.asarray(f)[..., 3] > 10
    ys, xs = np.where(al)
    return [f.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)) for f in fr]


# floor: the map's dirt with its faint tile checker
dirt = np.asarray(Image.open(DIRT).convert('RGB')).astype(float)
dirt = np.array([216.0, 184.0, 144.0]) + (dirt - dirt.reshape(-1, 3).mean(0)) * 0.9
big = np.concatenate([dirt, dirt[::-1]], 0)[:H, :W]
T = 59.55
yy, xx = np.mgrid[0:H, 0:W]
par = ((np.floor(yy / T) + np.floor(xx / T)) % 2)[..., None]
from PIL import ImageFilter
floor = Image.fromarray(np.clip(big * np.where(par == 0, 1.0, 0.965), 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8))
d = ImageDraw.Draw(floor)
fl = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
ft = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 30)
ink = (58, 40, 24)
title = 'Squished Battler - walking'
d.text(((W - d.textlength(title, font=ft)) / 2, 14), title, fill=ink, font=ft)

placed = []
for items, base in zip(rows, row_base):
    loaded = [(load(k, kind, n), lab, n, rate) for k, lab, kind, n, rate in items]
    slot = W / len(loaded)
    for j, (fr, lab, n, rate) in enumerate(loaded):
        cx = slot * (j + 0.5)
        w = fr[0].width
        tw = d.textlength(lab, font=fl)
        d.text((cx - tw / 2, base + 8), lab, fill=ink, font=fl)
        placed.append((fr, int(cx - w / 2), base, n, rate))

frames = []
for k in range(NFR):
    img = floor.copy().convert('RGBA')
    for fr, x, base, n, rate in placed:
        f = fr[int(np.floor(k * rate + 1e-6)) % n]
        img.alpha_composite(f, (x, base - f.height))
    frames.append(img.convert('RGB'))

# colour budget: characters and floor quantised separately so neither loses its colours
tiles = [f for fr, *_ in placed for f in fr[::2]]
sw = 1400
xs_, ys_, rh, pos = 0, 0, 0, []
for f in tiles:
    if xs_ + f.width > sw:
        xs_, ys_, rh = 0, ys_ + rh, 0
    pos.append((f, xs_, ys_))
    xs_ += f.width
    rh = max(rh, f.height)
sprites = Image.new('RGB', (sw, ys_ + rh), (128, 128, 128))
for f, x, y in pos:
    sprites.paste(f.convert('RGB'), (x, y), f)
palA = sprites.quantize(colors=168, method=Image.Quantize.MEDIANCUT, kmeans=4).getpalette()[:168 * 3]
palB = floor.convert('RGB').quantize(colors=85, method=Image.Quantize.MEDIANCUT, kmeans=4).getpalette()[:85 * 3]
pal = Image.new('P', (1, 1))
pal.putpalette(palA + [255, 255, 255, 12, 12, 12] + palB + [255, 0, 255])   # index 255 = 'unchanged'
q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
# every frame after the first only stores the pixels that changed; the rest is transparent
arrs = [np.asarray(x).copy() for x in q]
out = [q[0]]
for k in range(1, len(arrs)):
    a = arrs[k].copy()
    a[arrs[k] == arrs[k - 1]] = 255
    im = Image.fromarray(a, 'P')
    im.putpalette(pal.getpalette())
    out.append(im)
out[0].save(OUT, save_all=True, append_images=out[1:], duration=round(1000 / FPS), loop=0,
            optimize=False, transparency=255, disposal=1)
frames[0].save(OUT.replace('.gif', '_still.png'))
print('saved', OUT, len(out), 'frames')
