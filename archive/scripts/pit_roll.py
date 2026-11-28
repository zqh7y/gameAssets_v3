"""Avocado pit: it has no legs, it rolls. 12 frames, 30 degrees each, lowest point kept on the ground."""
import numpy as np
from PIL import Image

P = '/home/claude/squished_assets/parts/'
OUT = '/home/claude/squished_assets/anim'
NF = 12
src = Image.open(P + 'avocado_01.png').convert('RGBA')
a = np.asarray(src)[..., 3] > 20
ys, xs = np.where(a)
src = src.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
w, h = src.size
D = int(np.ceil(np.hypot(w, h))) + 4
frames = []
for i in range(NF):
    ang = -360.0 * i / NF                      # clockwise = rolling to the right
    big = Image.new('RGBa', (D, D), (0, 0, 0, 0))
    big.paste(src.convert('RGBa'), ((D - w) // 2, (D - h) // 2))
    r = big.rotate(ang, resample=Image.BICUBIC).convert('RGBA')
    al = np.asarray(r)[..., 3] > 60
    yy = np.where(al.any(1))[0]
    bottom = yy.max()
    canvas = Image.new('RGBA', (D, D), (0, 0, 0, 0))
    canvas.alpha_composite(r, (0, (D - 2) - bottom))   # lowest point on the same ground line
    frames.append(canvas)
sheet = Image.new('RGBA', (D * NF, D), (0, 0, 0, 0))
for i, f in enumerate(frames):
    f.save(f'{OUT}/avocado_pit_roll_{i}.png')
    sheet.paste(f, (i * D, 0))
sheet.save(f'{OUT}/avocado_pit_roll_sheet.png')
print('pit roll', NF, 'frames of', (D, D))
