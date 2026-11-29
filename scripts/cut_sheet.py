"""Cut a Gemini sheet (objects with dark outlines on a white background) into transparent PNGs.

Objects closer than GROUP px are kept together (a flash and its little sparks). Output files are numbered
in reading order (rows top to bottom, left to right), and a numbered contact sheet is written next to them.

usage: python3 cut_sheet.py sheet.png outdir [prefix] [rows]
env: GROUP (default 18), MIN_AREA (default 400)
"""
import os
import sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

src, outdir = sys.argv[1], sys.argv[2]
prefix = sys.argv[3] if len(sys.argv) > 3 else 'item'
NROWS = int(sys.argv[4]) if len(sys.argv) > 4 else 3
GROUP = int(os.environ.get('GROUP', '18'))
MIN_AREA = int(os.environ.get('MIN_AREA', '400'))
OUTLINE = np.array([26.0, 26.0, 26.0])
os.makedirs(outdir, exist_ok=True)

a = np.asarray(Image.open(src).convert('RGB')).astype(float)
H, W, _ = a.shape
mn = a.min(-1)
lum = a.mean(-1)
white = mn >= 236
lw, nw = ndi.label(white)
border = set(np.unique(np.concatenate([lw[0], lw[-1], lw[:, 0], lw[:, -1]]))) - {0}
bg = np.isin(lw, list(border))
obj = ~bg
lo, no = ndi.label(obj)
sizes = ndi.sum(obj, lo, range(1, no + 1))
obj &= np.isin(lo, 1 + np.where(sizes >= 6)[0])          # drop single specks of noise
groups, ng = ndi.label(ndi.binary_dilation(obj, iterations=GROUP))
items = []
for gi, sl in enumerate(ndi.find_objects(groups), 1):
    m = obj & (groups == gi)
    if m.sum() < MIN_AREA:
        continue
    ys, xs = np.where(m)
    items.append((ys.min(), ys.max(), xs.min(), xs.max(), gi))
# reading order: by row band, then left to right
items.sort(key=lambda t: (int(((t[0] + t[1]) / 2) // (H / NROWS)), (t[2] + t[3]) / 2))

sheet = Image.fromarray(a.astype(np.uint8)).convert('RGB')
d = ImageDraw.Draw(sheet)
for k, (y0, y1, x0, x1, gi) in enumerate(items):
    pad = 3
    Y0, Y1, X0, X1 = max(0, y0 - pad), min(H, y1 + pad + 1), max(0, x0 - pad), min(W, x1 + pad + 1)
    m = (obj & (groups == gi))[Y0:Y1, X0:X1]
    m = ndi.binary_fill_holes(m) & ~bg[Y0:Y1, X0:X1]       # keep enclosed white (smoke insides), never the outside
    rgb = a[Y0:Y1, X0:X1].copy()
    L = lum[Y0:Y1, X0:X1]
    alpha = m.astype(float)
    # anti-aliased rim: pixels just outside the object, and light pixels on its outer edge, become outline colour
    # with alpha = how much dark ink they hold
    ring_out = ndi.binary_dilation(m, iterations=2) & ~m
    edge_in = m & ~ndi.binary_erosion(m, iterations=1)
    for band in (ring_out, edge_in & (L > 90)):
        cov = np.clip((255 - L[band]) / (255 - OUTLINE.mean()), 0, 1)
        alpha[band] = cov
        rgb[band] = OUTLINE
    out = np.dstack([np.clip(rgb, 0, 255), np.clip(alpha, 0, 1) * 255]).astype(np.uint8)
    ys, xs = np.where(out[..., 3] > 6)
    out = out[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    name = f'{prefix}_{k:02d}'
    Image.fromarray(out, 'RGBA').save(f'{outdir}/{name}.png')
    d.rectangle([X0, Y0, X1, Y1], outline=(255, 0, 0), width=2)
    d.text((X0 + 3, Y0 + 2), str(k), fill=(255, 0, 0))
    print(name, out.shape[1], 'x', out.shape[0], 'at', X0, Y0)
sheet.save(f'{outdir}/{prefix}_index.png')
