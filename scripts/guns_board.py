"""Board: every fruit and veggie holding its gun (same scale), plus the gun icons."""
import json
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

sys.path.insert(0, '/home/claude/scripts')
from rig_fruit_weapon import add_stroke, ring_thickness

WD = '/home/claude/squished_assets/weapons/'
H_DIR = WD + 'held/'
OUT = WD + 'fruit_guns_prototype.png'
BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
INK = (52, 36, 22)
SC, GAP = 0.75, 70
rows = [
    [('grape', 'm4a1', 'Grape', 'M4A1'), ('cherry', 'ak47', 'Cherry', 'AK-47'),
     ('malina', 'shotgun', 'Malina', 'Shotgun'), ('malina_mini', 'pistol', 'Mini malina', 'Pistol')],
    [('tomato', 'uzi', 'Tomato', 'Uzi'), ('potato', 'rpg', 'Potato', 'RPG'), ('avocado', 'sniper', 'Avocado', 'Sniper rifle')],
]
icons = [('m4a1', 'M4A1'), ('ak47', 'AK-47'), ('shotgun', 'Shotgun'), ('pistol', 'Pistol'), ('uzi', 'Uzi'), ('rpg', 'RPG'),
         ('sniper', 'Sniper rifle')]
W, H = 1140, 1350
d = np.asarray(Image.open('/home/claude/squished_assets/bush_set/dirt_texture.png').convert('RGB')).astype(float)
d = np.array([216.0, 184.0, 144.0]) + (d - d.reshape(-1, 3).mean(0)) * 0.9
dirt = Image.fromarray(np.clip(d, 0, 255).astype(np.uint8))
board = Image.new('RGBA', (W, H))
for y in range(0, H, dirt.height):
    for x in range(0, W, dirt.width):
        board.paste(dirt, (x, y))
board = board.filter(ImageFilter.GaussianBlur(0.6))
dr = ImageDraw.Draw(board)
ft, fl, fs = ImageFont.truetype(BOLD, 40), ImageFont.truetype(BOLD, 24), ImageFont.truetype(BOLD, 21)


def pill(text, font, cx, cy, fill=(246, 230, 200, 235)):
    tw = dr.textlength(text, font=font)
    h = font.size * 1.45
    dr.rounded_rectangle([cx - tw / 2 - 18, cy - h / 2, cx + tw / 2 + 18, cy + h / 2], radius=h / 2, fill=fill,
                         outline=INK + (255,), width=3)
    dr.text((cx - tw / 2, cy - font.size * 0.62), text, fill=INK + (255,), font=font)


pill('Fruit guns - prototype', ft, W / 2, 48)
base_y = [370, 768]
for row, base in zip(rows, base_y):
    items = []
    for fruit, gun, who, gname in row:
        img = Image.open(f'{H_DIR}{fruit}_{gun}.png').convert('RGBA')
        bc = json.load(open(f'{H_DIR}{fruit}_{gun}.json'))['body_cx'] * SC
        img = img.resize((int(img.width * SC), int(img.height * SC)), Image.LANCZOS)
        items.append((img, bc, gname, who))
    total = sum(im.width for im, *_ in items) + GAP * (len(items) - 1)
    x = (W - total) / 2
    for im, bc, gname, who in items:
        a = np.asarray(im)[..., 3] > 8
        ys = np.where(a.any(1))[0]
        board.alpha_composite(im, (int(x), int(base - ys.max() - 1)))
        cx = x + bc
        for text, font, dy in ((gname, fl, 12), (who, fs, 44)):
            tw = dr.textlength(text, font=font)
            dr.text((cx - tw / 2, base + dy), text, fill=INK + (255,), font=font)
        x += im.width + GAP

# gun icons: similar visual size, bold outline for small sizes
pill('Gun icons', fs, W / 2, 885, fill=(255, 238, 170, 235))
icon_imgs = []
for g, name in icons:
    im = Image.open(WD + g + '.png').convert('RGBA')
    k = 112 / np.sqrt(im.width * im.height)
    k = min(k, 236 / im.width)
    t_native = ring_thickness(np.asarray(im).astype(float), range(int(im.height * 0.05), int(im.height * 0.95))) or 8.0
    im = im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS)
    im, _ = add_stroke(im, 4.0 - t_native * k, [])
    icon_imgs.append((im, name))
for r, part in enumerate((icon_imgs[:4], icon_imgs[4:])):
    total = sum(im.width for im, _ in part) + 60 * (len(part) - 1)
    x = (W - total) / 2
    mid = 1000 + r * 220
    for im, name in part:
        board.alpha_composite(im, (int(x), int(mid - im.height / 2)))
        tw = dr.textlength(name, font=fs)
        dr.text((x + im.width / 2 - tw / 2, mid + 70), name, fill=INK + (255,), font=fs)
        x += im.width + 60
board.convert('RGB').save(OUT, optimize=True)
print(OUT, board.size)
