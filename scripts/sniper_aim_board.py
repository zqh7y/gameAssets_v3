"""Board: the avocado aiming its sniper rifle through the scope, A = other eye open, B = other eye closed."""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

sys.path.insert(0, '/home/claude/scripts')
import rig_fruit_weapon as RW

WD = '/home/claude/squished_assets/weapons/'
OUT = WD + 'avocado_sniper_aim.png'
BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
INK = (52, 36, 22)
SC = 1.25

open_img, _ = RW.hold('avocado', 'sniper')                       # A: held/avocado_sniper.png
spec_a = RW.WEAPONS['sniper']
RW.WEAPONS['sniper'] = dict(spec_a, squint=True)                  # same rifle art, the left eye painted shut
closed_img, _ = RW.hold('avocado', 'sniper', out_name='avocado_sniper_eyeclosed')   # B
RW.WEAPONS['sniper'] = spec_a

W, H = 1180, 600
d = np.asarray(Image.open('/home/claude/squished_assets/bush_set/dirt_texture.png').convert('RGB')).astype(float)
d = np.array([216.0, 184.0, 144.0]) + (d - d.reshape(-1, 3).mean(0)) * 0.9
dirt = Image.fromarray(np.clip(d, 0, 255).astype(np.uint8))
board = Image.new('RGBA', (W, H))
for y in range(0, H, dirt.height):
    for x in range(0, W, dirt.width):
        board.paste(dirt, (x, y))
board = board.filter(ImageFilter.GaussianBlur(0.6))
dr = ImageDraw.Draw(board)
fl, fs = ImageFont.truetype(BOLD, 27), ImageFont.truetype(BOLD, 19)
base = 495
for k, (img, title, sub) in enumerate(((open_img, 'A - other eye open', 'the face stays as it is'),
                                       (closed_img, 'B - other eye closed', 'classic one-eye aim'))):
    im = img.resize((int(img.width * SC), int(img.height * SC)), Image.LANCZOS)
    a = np.asarray(im)[..., 3] > 8
    ys = np.where(a.any(1))[0]
    cx = W / 4 + k * W / 2
    board.alpha_composite(im, (int(cx - im.width / 2), int(base - ys.max() - 1)))
    for text, font, dy in ((title, fl, 20), (sub, fs, 58)):
        tw = dr.textlength(text, font=font)
        dr.text((cx - tw / 2, base + dy), text, fill=INK + (255,), font=font)
board.convert('RGB').save(OUT, optimize=True)
print(OUT, board.size)
