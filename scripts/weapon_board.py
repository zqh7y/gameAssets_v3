"""Prototype board: every fruit holding its weapon, at the same scale, on the dirt floor, with labels."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

H_DIR = '/home/claude/squished_assets/weapons/held/'
OUT = '/home/claude/squished_assets/weapons/weapons_prototype.png'
SC = 0.6
CELL_W, CHAR_H, LAB_H = 380, 236, 74
TITLE_H, RARE_H = 84, 54
BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
REG = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
INK = (52, 36, 22)
rows = [
    [('grape', 'squirt_gun', 'Grape', 'Squirt gun', 'Fast weak shots, pushes ants back'),
     ('cherry', 'cherry_bomb', 'Cherry', 'Cherry bombs', 'Blows up a group of small ants'),
     ('malina', 'seed_shotgun', 'Malina', 'Seed shotgun', 'Spray of seeds up close')],
    [('tomato', 'ketchup', 'Tomato', 'Ketchup', 'Sticky stream that slows ants'),
     ('potato', 'spud_cannon', 'Potato', 'Spud cannon', 'Heavy shot, knocks back big ants'),
     ('avocado', 'pit_ball', 'Avocado', 'Pit bowling', 'Rolls through a line of ants')],
    [('malina_mini', 'fly_swatter', 'Any fruit', 'Fly swatter', 'One big swat on small ants'),
     ('grape', 'magnifier', 'Any fruit', 'Magnifying glass', 'Sunbeam that burns in a line'),
     ('cherry', 'pepper_shaker', 'Any fruit', 'Pepper shaker', 'Sneeze cloud, ants freeze 2 s')],
]
W = CELL_W * 3
H = TITLE_H + 3 * (CHAR_H + LAB_H) + RARE_H + 20
d = np.asarray(Image.open('/home/claude/squished_assets/bush_set/dirt_texture.png').convert('RGB')).astype(float)
d = np.array([216.0, 184.0, 144.0]) + (d - d.reshape(-1, 3).mean(0)) * 0.9
dirt = Image.fromarray(np.clip(d, 0, 255).astype(np.uint8))
board = Image.new('RGBA', (W, H))
for y in range(0, H, dirt.height):
    for x in range(0, W, dirt.width):
        board.paste(dirt, (x, y))
board = board.filter(ImageFilter.GaussianBlur(0.6))
dr = ImageDraw.Draw(board)
ft, fn, fs, fr = (ImageFont.truetype(BOLD, 40), ImageFont.truetype(BOLD, 24), ImageFont.truetype(REG, 17),
                  ImageFont.truetype(BOLD, 26))


def pill(text, font, cx, cy, fill=(246, 230, 200, 235)):
    tw = dr.textlength(text, font=font)
    h = font.size * 1.45
    dr.rounded_rectangle([cx - tw / 2 - 18, cy - h / 2, cx + tw / 2 + 18, cy + h / 2], radius=h / 2, fill=fill,
                         outline=INK + (255,), width=3)
    dr.text((cx - tw / 2, cy - font.size * 0.62), text, fill=INK + (255,), font=font)


pill('Fruit weapons - prototype', ft, W / 2, TITLE_H / 2 + 4)
y0 = TITLE_H
for r, row in enumerate(rows):
    if r == 2:
        pill('Rare cards - any fruit can get them', fr, W / 2, y0 + RARE_H / 2, fill=(255, 238, 170, 235))
        y0 += RARE_H
    base = y0 + CHAR_H - 6
    for c, (fruit, weapon, who, wname, what) in enumerate(row):
        im = Image.open(f'{H_DIR}{fruit}_{weapon}.png').convert('RGBA')
        im = im.resize((int(im.width * SC), int(im.height * SC)), Image.LANCZOS)
        a = np.asarray(im)[..., 3] > 8
        ys, xs = np.where(a)
        cx = CELL_W * (c + 0.5)
        # centre the character's body (not the weapon) a little left of the cell centre: weapons point right
        import json
        body_cx = json.load(open(f'{H_DIR}{fruit}_{weapon}.json'))['body_cx'] * SC
        x = int(cx - body_cx - (10 if weapon == 'seed_shotgun' else 38))
        board.alpha_composite(im, (x, int(base - ys.max() - 1)))
        title = f'{who} - {wname}'
        tw = dr.textlength(title, font=fn)
        dr.text((cx - tw / 2, base + 10), title, fill=INK + (255,), font=fn)
        tw = dr.textlength(what, font=fs)
        dr.text((cx - tw / 2, base + 44), what, fill=INK + (255,), font=fs)
    y0 += CHAR_H + LAB_H
board.convert('RGB').save(OUT, optimize=True)
print(OUT, board.size)
