"""All brawlers walking on the dirt floor, as one looping GIF (20 fps, 4 s)."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

A = '/home/claude/squished_assets/anim/'
DIRT = '/home/claude/squished_assets/bush_set/dirt_texture.png'
OUT = '/home/claude/squished_assets/walk_preview.gif'
GIF_FPS = 20
SECONDS = 4.0
SC = 0.46
W, H = 1240, 600

fruits = [('cherry', 'Cherry', 'walk', 8, 10), ('grape', 'Grape', 'walk', 8, 10), ('malina', 'Malina', 'walk', 8, 10),
          ('malina_mini', 'Mini malina', 'walk', 8, 10), ('tomato', 'Tomato', 'walk', 8, 10),
          ('potato', 'Potato', 'walk', 8, 10), ('avocado', 'Avocado', 'walk', 8, 10),
          ('avocado_pit', 'Avocado pit', 'roll', 12, 15)]
ants = [('ant_small', 'Small ant', 'walk', 8, 12), ('ant_fast', 'Fast ant', 'walk', 8, 18),
        ('ant_strong', 'Strong ant', 'walk', 8, 8), ('ant_queen', 'Queen', 'walk', 8, 6)]


def load(key, kind, n):
    fr = [Image.open(f'{A}{key}_{kind}_{i}.png').convert('RGBA') for i in range(n)]
    fr = [f.resize((int(f.width * SC), int(f.height * SC)), Image.LANCZOS) for f in fr]
    # trim to the union of all frames' visible area, keep a common box
    al = np.zeros((fr[0].height, fr[0].width), bool)
    for f in fr:
        al |= np.asarray(f)[..., 3] > 10
    ys, xs = np.where(al)
    box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    return [f.crop(box) for f in fr]


# floor
dirt = np.asarray(Image.open(DIRT).convert('RGB')).astype(float)
dirt = np.array([216.0, 184.0, 144.0]) + (dirt - dirt.reshape(-1, 3).mean(0)) * 0.9
wide = np.concatenate([dirt, dirt[:, ::-1]], 1)[:H, :W]
T = 59.55
yy, xx = np.mgrid[0:H, 0:W]
par = ((np.floor(yy / T) + np.floor(xx / T)) % 2)[..., None]
floor = Image.fromarray(np.clip(wide * np.where(par == 0, 1.0, 0.965), 0, 255).astype(np.uint8))
d = ImageDraw.Draw(floor)
fl = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 17)
fb = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 26)
ink = (58, 40, 24)


def layout(items, base, title, ty):
    d.text((24, ty), title, fill=ink, font=fb)
    loaded = [(load(k, kind, n), lab, fps, n) for k, lab, kind, n, fps in items]
    slots = [max(fr[0].width, d.textlength(lab, font=fl)) for fr, lab, *_ in loaded]
    gap = (W - 48 - sum(slots)) / (len(loaded) - 1)
    x = 24
    placed = []
    for (fr, lab, fps, n), sw in zip(loaded, slots):
        w = fr[0].width
        tw = d.textlength(lab, font=fl)
        d.text((x + (sw - tw) / 2, base + 10), lab, fill=ink, font=fl)
        placed.append((fr, int(x + (sw - w) / 2), base, fps, n))
        x += sw + gap
    return placed


placed = layout(fruits, 250, 'Fruits & veggies', 14) + layout(ants, 540, 'Ants', 300)
NFR = int(SECONDS * GIF_FPS)
frames = []
for k in range(NFR):
    t = k / GIF_FPS
    img = floor.copy().convert('RGBA')
    for fr, x, base, fps, n in placed:
        f = fr[int(np.floor(t * fps + 1e-6)) % n]
        img.alpha_composite(f, (x, base - f.height))
    frames.append(img.convert('RGB'))
# one shared palette so the floor does not flicker; the characters are given extra weight
# so their colours (highlights, stems, leaves) survive the 255-colour limit
tiles = []
for fr, *_ in placed:
    tiles += fr[::2]
rows, x, y, rowh = [], 0, 0, 0
for f in tiles:
    if x + f.width > W:
        x, y, rowh = 0, y + rowh, 0
    rows.append((f, x, y))
    x += f.width
    rowh = max(rowh, f.height)
sprites = Image.new('RGB', (W, y + rowh), (128, 128, 128))
for f, x, y in rows:
    sprites.paste(f.convert('RGB'), (x, y), f)
# separate colour budgets: 128 colours for the characters, 127 for the floor
palA = sprites.quantize(colors=168, method=Image.Quantize.MEDIANCUT, kmeans=4).getpalette()[:168 * 3]
palB = floor.convert('RGB').quantize(colors=85, method=Image.Quantize.MEDIANCUT, kmeans=4).getpalette()[:85 * 3]
pal = Image.new('P', (1, 1))
pal.putpalette(palA + [255, 255, 255, 12, 12, 12] + palB + [0, 0, 0])
q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
q[0].save(OUT, save_all=True, append_images=q[1:], duration=int(1000 / GIF_FPS), loop=0, optimize=True)
frames[0].save(OUT.replace('.gif', '_still.png'))
print('saved', OUT, len(q), 'frames')
