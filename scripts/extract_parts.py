"""Cut every object out of a full-size Gemini sheet (white background) as a clean
transparent PNG and write an index image with each part's number.
usage: extract_parts.py sheet.png outdir prefix"""
import sys
import os
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

src, outdir, prefix = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(outdir, exist_ok=True)
im = np.asarray(Image.open(src).convert('RGB')).astype(float)
H, W, _ = im.shape
mn = im.min(-1)
obj = mn < 232
obj = ndi.binary_closing(obj, np.ones((5, 5)))
obj = ndi.binary_fill_holes(obj)
# merge small nearby bits (antennae, crown spikes, eye glints) into their object
grp = ndi.binary_dilation(obj, iterations=9)
lab, n = ndi.label(grp)
parts = []
for i, sl in enumerate(ndi.find_objects(lab), 1):
    m = (lab[sl] == i) & obj[sl]
    if m.sum() < 400:
        continue
    y0, y1 = sl[0].start, sl[0].stop
    x0, x1 = sl[1].start, sl[1].stop
    pad = 6
    Y0, Y1, X0, X1 = max(0, y0 - pad), min(H, y1 + pad), max(0, x0 - pad), min(W, x1 + pad)
    sub = im[Y0:Y1, X0:X1]
    smn = mn[Y0:Y1, X0:X1]
    mm = np.zeros(smn.shape, bool)
    mm[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0] = m
    ring = ndi.binary_dilation(mm, iterations=2)
    core = ndi.binary_erosion(mm, iterations=2)
    a = np.clip((252 - smn) / 52.0, 0, 1) * ring
    a[core] = 1.0
    a3 = a[..., None]
    rgb = np.where(a3 > 0.02, (sub - (1 - a3) * 255) / np.maximum(a3, 0.02), 0)
    out = np.dstack([np.clip(rgb, 0, 255), a * 255]).astype(np.uint8)
    k = len(parts)
    path = os.path.join(outdir, f'{prefix}_{k:02d}.png')
    Image.fromarray(out, 'RGBA').save(path)
    parts.append(dict(k=k, file=path, x=int(X0), y=int(Y0), w=int(X1 - X0), h=int(Y1 - Y0)))
json.dump(parts, open(os.path.join(outdir, f'{prefix}_parts.json'), 'w'), indent=1)
ov = Image.open(src).convert('RGB')
d = ImageDraw.Draw(ov)
f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 26)
for p in parts:
    d.rectangle([p['x'], p['y'], p['x'] + p['w'], p['y'] + p['h']], outline=(255, 0, 0), width=2)
    d.text((p['x'] + 3, p['y'] + 2), str(p['k']), fill=(0, 0, 255), font=f)
ov.save(os.path.join(outdir, f'{prefix}_index.png'))
print(prefix, len(parts), 'parts:', [(p['k'], p['x'], p['y'], p['w'], p['h']) for p in parts])
