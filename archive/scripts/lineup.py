"""All fruits and ants side by side on the approved dirt floor, labeled."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

D = 'squished_assets/cutouts'
DIRT = 'squished_assets/bush_set/dirt_texture.png'
OUT = 'squished_assets/characters_lineup.png'
fruits = [('cherry', 'Cherry'), ('grape', 'Grape'), ('malina', 'Malina'), ('malina_mini', 'Mini malina'),
          ('tomato', 'Tomato'), ('potato', 'Potato'), ('avocado', 'Avocado'), ('avocado_pit', 'Avocado pit')]
ants = [('ant_small', 'Small ant'), ('ant_fast', 'Fast ant'), ('ant_strong', 'Strong ant'), ('ant_queen', 'Queen')]
SC = 1.25
W, H = 1500, 760
# floor: the map's dirt + faint tile checker (dirt tiled with a mirrored copy to fill the width)
dirt = np.asarray(Image.open(DIRT).convert('RGB')).astype(float)
dirt = np.array([216.0, 184.0, 144.0]) + (dirt - dirt.reshape(-1, 3).mean(0)) * 0.9
wide = np.concatenate([dirt, dirt[:, ::-1]], 1)[:H, :W]
T = 59.55 * 1.25
yy, xx = np.mgrid[0:H, 0:W]
par = ((np.floor(yy / T) + np.floor(xx / T)) % 2)[..., None]
bg = Image.fromarray(np.clip(wide * np.where(par == 0, 1.0, 0.965), 0, 255).astype(np.uint8))
d = ImageDraw.Draw(bg)
fb = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 34)
fl = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
ink = (58, 40, 24)


def row(items, title, top, base):
    d.text((30, top), title, fill=ink, font=fb)
    sprites = []
    for key, label in items:
        im = Image.open(f'{D}/{key}.png').convert('RGBA')
        a = np.asarray(im).copy()
        from scipy import ndimage as ndi
        lab, n = ndi.label(a[..., 3] > 40, np.ones((3, 3)))
        if n > 1:
            sizes = ndi.sum(a[..., 3] > 40, lab, range(1, n + 1))
            for i, sz in enumerate(sizes, 1):
                if sz < 40:   # stray specks from the sheet
                    a[ndi.binary_dilation(lab == i, iterations=2), 3] = 0
        im = Image.fromarray(a, 'RGBA')
        im = im.resize((int(im.width * SC), int(im.height * SC)), Image.LANCZOS)
        sprites.append((im, label))
    total = sum(s.width for s, _ in sprites)
    gap = (W - 60 - total) / (len(sprites) - 1) if len(sprites) > 1 else 0
    x = 30
    for im, label in sprites:
        y = base - im.height
        bg.paste(im, (int(x), int(y)), im)
        tw = d.textlength(label, font=fl)
        d.text((x + (im.width - tw) / 2, base + 12), label, fill=ink, font=fl)
        x += im.width + gap


row(fruits, 'Fruits & veggies', 18, 330)
row(ants, 'Ants', 400, 690)
bg.save(OUT)
print('saved', OUT, bg.size)
