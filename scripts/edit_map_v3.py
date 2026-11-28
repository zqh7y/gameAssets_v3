"""Map v3: remove the objects Artem marked red, add tall bushes where he marked green.
usage: edit_map_v3.py src.png dst.png [bushA.png bushB.png]"""
import sys
import numpy as np
from PIL import Image, ImageFilter

src, dst = sys.argv[1], sys.argv[2]
sprites = sys.argv[3:5]
im = np.asarray(Image.open(src).convert('RGB')).copy()
H, W, _ = im.shape
CX0, CW, RY0, RH = -3.05, 59.55, 3.4, 59.6
cc = np.floor((np.arange(W) - CX0) / CW).astype(int)
rr = np.floor((np.arange(H) - RY0) / RH).astype(int)
par = (rr[:, None] + cc[None, :]) % 2
floor = np.where(par[..., None] == 0, 255, 247).astype(np.uint8) * np.ones(3, np.uint8)

REMOVE = [  # x0, x1, y0, y1 in map pixels
    (170, 245, 8, 64), (350, 420, 8, 64), (528, 598, 8, 64),        # ant holes
    (286, 364, 174, 251), (406, 482, 174, 251),                     # single crates, row 3
    (0, 152, 288, 440), (616, 768, 288, 440),                       # corner bushes, rows 5-6
    (0, 152, 700, 856), (616, 768, 700, 856),                       # corner bushes, rows 12-13
    (166, 245, 1126, 1203), (523, 602, 1126, 1203),                 # single crates, row 19
]
for x0, x1, y0, y1 in REMOVE:
    im[y0:y1, x0:x1] = floor[y0:y1, x0:x1]

res = Image.fromarray(im)
if sprites:
    # tall bushes on the outer side of the 4 standing crate walls (col 2 and col 10)
    RIGHT_EDGE = 169          # 3 px gap before the crate wall at col 3
    for spr_path, bottom in zip(sprites, (484, 783)):
        spr = Image.open(spr_path).convert('RGBA')
        h = 134
        w = round(spr.width * h / spr.height)
        spr = spr.convert('RGBa').resize((w, h), Image.LANCZOS).convert('RGBA')
        x = RIGHT_EDGE - w
        mir = spr.transpose(Image.FLIP_LEFT_RIGHT)
        for img, px in ((spr, x), (mir, W - x - w)):
            # 1 px thicker outline so it matches the line weight of the other objects
            sil = img.getchannel('A').point(lambda v: 255 if v > 60 else 0).filter(ImageFilter.MaxFilter(3))
            sil = sil.filter(ImageFilter.GaussianBlur(0.6))
            res.paste((28, 28, 28), (px, bottom - h), sil)
            res.paste(img, (px, bottom - h), img)
        print('bush', w, h, 'at x', x, '..', x + w, 'and', W - x - w, '..', W - x, 'y', bottom - h, '..', bottom)
res.save(dst)
print('saved', dst)
