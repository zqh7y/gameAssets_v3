"""Same armies on three grid sizes at true unit scale: now 13x23, 17x30, 18x32 (whole map on one 9:16 screen)."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

A = '/home/claude/squished_assets/anim/'
Wp, Hp = 768, 1376
d = np.asarray(Image.open('/home/claude/squished_assets/bush_set/dirt_texture.png').convert('RGB')).astype(float)
d = np.array([216.0, 184.0, 144.0]) + (d - d.reshape(-1, 3).mean(0)) * 0.9
dirt = np.clip(d, 0, 255)
SIZE = {'grape': (1.0, 1.0), 'cherry': (1.1, 1.1), 'malina': (1.1, 1.1), 'tomato': (1.15, 1.1), 'potato': (1.2, 1.15),
        'avocado': (1.15, 1.25), 'ant_small': (1.0, 1.0), 'ant_fast': (1.05, 1.0), 'ant_strong': (1.2, 1.15), 'ant_queen': (1.2, 1.25)}
SPR = {}
for n in SIZE:
    im = Image.open(f'{A}{n}_walk_0.png').convert('RGBA')
    a = np.asarray(im)[..., 3] > 40
    ys, xs = np.where(a)
    SPR[n] = im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
fruits = ['grape'] * 10 + ['cherry'] * 5 + ['malina'] * 4 + ['tomato'] * 4 + ['potato'] * 4 + ['avocado'] * 3
ants = ['ant_small'] * 8 + ['ant_fast'] * 3 + ['ant_strong'] * 2 + ['ant_queen']
BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'


def panel(cols, rows, title, sub, seed=4):
    t = Wp / cols
    y0 = (Hp - rows * t) / 2
    yy, xx = np.mgrid[0:Hp, 0:Wp]
    par = ((np.floor((yy - y0) / t) + np.floor(xx / t)) % 2)[..., None]
    floor = dirt[:Hp, :Wp] * np.where(par == 0, 1.0, 0.965)
    img = Image.fromarray(floor.astype(np.uint8)).convert('RGBA')
    rng = np.random.default_rng(seed)
    order = list(rng.permutation(fruits))

    def place(name, cx, by):
        w, h = SIZE[name]
        s = SPR[name]
        k = min(w * t / s.width, h * t / s.height)
        sp = s.resize((max(1, int(s.width * k)), max(1, int(s.height * k))), Image.LANCZOS)
        img.alpha_composite(sp, (int(cx - sp.width / 2), int(by - sp.height)))
    # fruits: start zone, 1.25-tile spacing, rows from the bottom
    per_row = 10
    for i, n in enumerate(order):
        r, c = divmod(i, per_row)
        cx = Wp / 2 + (c - (per_row - 1) / 2) * 1.25 * t + rng.uniform(-0.12, 0.12) * t
        by = y0 + (rows - 0.6 - r * 1.3) * t + rng.uniform(-0.1, 0.1) * t
        place(n, cx, by)
    # ants: top rows
    for i, n in enumerate(ants):
        r, c = divmod(i, 7)
        cx = Wp / 2 + (c - 3) * 1.45 * t + rng.uniform(-0.12, 0.12) * t
        by = y0 + (1.4 + r * 1.4) * t
        place(n, cx, by)
    dr = ImageDraw.Draw(img)
    f1, f2 = ImageFont.truetype(BOLD, 40), ImageFont.truetype(BOLD, 26)
    for text, f, cy, fill in ((title, f1, Hp / 2 - 40, (255, 248, 236, 240)), (sub, f2, Hp / 2 + 22, (255, 248, 236, 225))):
        tw = dr.textlength(text, font=f)
        hh = f.size * 1.5
        dr.rounded_rectangle([Wp / 2 - tw / 2 - 20, cy - hh / 2, Wp / 2 + tw / 2 + 20, cy + hh / 2], radius=hh / 2,
                             fill=fill, outline=(40, 28, 18, 255), width=4)
        dr.text((Wp / 2 - tw / 2, cy - f.size * 0.62), text, fill=(40, 28, 18, 255), font=f)
    return img.convert('RGB')


ps = [panel(13, 23, 'NOW  13 x 23', 'units 100%'), panel(17, 30, '17 x 30', 'units 77%, room +70%'),
      panel(18, 32, '18 x 32', 'units 72%, room +93%')]
gap = 24
out = Image.new('RGB', (3 * Wp + 2 * gap, Hp), (20, 14, 8))
for i, p in enumerate(ps):
    out.paste(p, (i * (Wp + gap), 0))
out.save('/home/claude/squished_assets/map_size/map_size_compare.png', optimize=True)
out.resize((out.width // 3, out.height // 3), Image.LANCZOS).save('/tmp/size_cmp_small.png')
print(out.size)
