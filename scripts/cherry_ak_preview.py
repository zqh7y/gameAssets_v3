"""Preview of the cherry's AK-47: big close-up, the AK on its own, and a lineup next to other armed fruits."""
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

H_DIR = '/home/claude/squished_assets/weapons/held/'
OUT = '/home/claude/squished_assets/weapons/cherry_ak47_preview.png'
BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
INK = (52, 36, 22)
W, H = 1140, 1060
d = np.asarray(Image.open('/home/claude/squished_assets/bush_set/dirt_texture.png').convert('RGB')).astype(float)
d = np.array([216.0, 184.0, 144.0]) + (d - d.reshape(-1, 3).mean(0)) * 0.9
dirt = Image.fromarray(np.clip(d, 0, 255).astype(np.uint8))
board = Image.new('RGBA', (W, H))
for y in range(0, H, dirt.height):
    for x in range(0, W, dirt.width):
        board.paste(dirt, (x, y))
board = board.filter(ImageFilter.GaussianBlur(0.6))
dr = ImageDraw.Draw(board)
ft, fl, fs = ImageFont.truetype(BOLD, 40), ImageFont.truetype(BOLD, 26), ImageFont.truetype(BOLD, 22)


def pill(text, font, cx, cy, fill=(246, 230, 200, 235)):
    tw = dr.textlength(text, font=font)
    h = font.size * 1.45
    dr.rounded_rectangle([cx - tw / 2 - 18, cy - h / 2, cx + tw / 2 + 18, cy + h / 2], radius=h / 2, fill=fill,
                         outline=INK + (255,), width=3)
    dr.text((cx - tw / 2, cy - font.size * 0.62), text, fill=INK + (255,), font=font)


def place(img, sc, cx_body, base, body_cx):
    im = img.resize((int(img.width * sc), int(img.height * sc)), Image.LANCZOS)
    a = np.asarray(im)[..., 3] > 8
    ys = np.where(a.any(1))[0]
    board.alpha_composite(im, (int(cx_body - body_cx * sc), int(base - ys.max() - 1)))


pill('Cherry - AK-47', ft, W / 2, 46)
# close-up
ch = Image.open(H_DIR + 'cherry_ak47.png').convert('RGBA')
bcx = json.load(open(H_DIR + 'cherry_ak47.json'))['body_cx']
place(ch, 1.6, 300, 560, bcx)
# the AK on its own (with its line weight matched to the close-up)
ak = Image.open('/home/claude/squished_assets/weapons/ak47.png').convert('RGBA')
k = 430 / ak.width
ak = ak.resize((430, int(ak.height * k)), Image.LANCZOS)
board.alpha_composite(ak, (int(850 - ak.width / 2), int(330 - ak.height / 2)))
tw = dr.textlength('Minimal AK-47', font=fl)
dr.text((850 - tw / 2, 330 + ak.height / 2 + 18), 'Minimal AK-47', fill=INK + (255,), font=fl)
# lineup next to the others, same scale
pill('Next to the other armed fruits, same scale', fs, W / 2, 630, fill=(255, 238, 170, 235))
row = [('grape_squirt_gun', 'Grape'), ('cherry_ak47', 'Cherry'), ('malina_seed_shotgun', 'Malina'), ('potato_spud_cannon', 'Potato')]
SCL, GAP = 0.6, 46
items = []
for f, lab in row:
    img = Image.open(H_DIR + f + '.png').convert('RGBA')
    bc = json.load(open(H_DIR + f + '.json'))['body_cx']
    items.append((img, lab, bc * SCL, img.width * SCL))       # body centre and width at the row's scale
total = sum(w for *_, w in items) + GAP * (len(items) - 1)
x = (W - total) / 2
for img, lab, bc, w in items:
    cx = x + bc
    place(img, SCL, cx, 960, bc / SCL)
    tw = dr.textlength(lab, font=fs)
    dr.text((cx - tw / 2, 975), lab, fill=INK + (255,), font=fs)
    x += w + GAP
board.convert('RGB').save(OUT, optimize=True)
print(OUT, board.size)
