"""Name the cut Gemini drama pieces (boss bar, warning band and plate, sunburst, combo badge, winged banner).

The boss bar frame's empty bar and its round medallion are made see-through, so the game can draw the health fill
and the boss's face behind the frame; their boxes go to drama.json, with the warning band's stripe repeat.

usage: python3 drama_pieces.py <cut dir> <out dir>
"""
import json
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
NAMES = {0: 'boss_bar_frame', 1: 'sunburst', 2: 'warning_band', 3: 'combo_badge', 4: 'warning_plate', 5: 'winged_banner'}
info = {}
for i, name in NAMES.items():
    im = Image.open(f'{src}/drama_{i:02d}.png').convert('RGBA')
    a = np.asarray(im).copy()
    if name == 'boss_bar_frame':
        rgb = a[..., :3].astype(int)
        white = (rgb.min(-1) >= 225) & (a[..., 3] > 0)
        lab, n = ndi.label(white)
        sizes = ndi.sum(white, lab, range(1, n + 1))
        holes = []
        for k in np.argsort(sizes)[::-1][:2]:
            sl = ndi.find_objects(lab)[k]
            m = lab == k + 1
            m = ndi.binary_dilation(m, iterations=2) & (rgb.min(-1) >= 170)   # take the soft edge pixels too
            a[m, 3] = 0
            y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop
            holes.append({'x': x0, 'y': y0, 'w': x1 - x0, 'h': y1 - y0})
        holes.sort(key=lambda h: h['w'] / h['h'])            # the round medallion first, then the long bar
        med, bar = holes
        info[name] = {'size': [im.width, im.height],
                      'medallion': {'cx': med['x'] + med['w'] / 2, 'cy': med['y'] + med['h'] / 2, 'r': min(med['w'], med['h']) / 2},
                      'bar': bar}
    elif name == 'warning_band':
        rgb = a[..., :3].astype(float)
        row = rgb[a.shape[0] // 2, :, 0] - rgb[a.shape[0] // 2, :, 1]       # red minus green: stripes stand out
        x0, x1 = 60, a.shape[1] - 60
        r = row[x0:x1] - row[x0:x1].mean()
        ac = [float((r[:-p] * r[p:]).mean()) for p in range(20, 120)]
        period = 20 + int(np.argmax(ac))
        alpha_rows = np.where(a[..., 3].max(1) > 0)[0]
        info[name] = {'size': [im.width, im.height], 'period': period, 'cap': 30}
    else:
        info[name] = {'size': [im.width, im.height]}
    Image.fromarray(a).save(f'{out}/{name}.png')
json.dump(info, open(f'{out}/drama.json', 'w'), indent=1)
print(json.dumps(info, indent=1))
