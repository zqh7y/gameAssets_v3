"""Split the moving parts out of the approved gun art (the art itself is not redrawn):
- shotgun: the wooden pump comes off; behind it the magazine tube is continued from the bare stretch next to it
- rpg: the rocket (warhead) comes off the front of the tube
Every part is saved at the full size of its gun image, in the same place, so it lines up when drawn on top."""
import json
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

W = '/home/claude/squished_assets/weapons/'
OUT = W + 'parts/'


def save(arr, name):
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGBA').save(OUT + name + '.png')


def shotgun():
    a = np.asarray(Image.open(W + 'shotgun.png').convert('RGBA')).astype(float)
    H, Wd = a.shape[:2]
    r, g, b, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    box = np.zeros((H, Wd), bool)
    box[20:70, 424:586] = True
    wood = (al > 128) & (r > g + 25) & (r > 90) & box
    lab, n = ndi.label(wood)
    sizes = ndi.sum(wood, lab, range(1, n + 1))
    core = lab == (np.argmax(sizes) + 1)
    rows = np.arange(H)[:, None] >= 22
    pump = ndi.binary_fill_holes(ndi.binary_dilation(core, iterations=8)) & (al > 0) & box & rows
    # the bare magazine tube between the receiver and the pump, one column, continued under the pump;
    # the whole area the pump covered (and its soft edge) is replaced, so no speck of it stays behind
    ref = a[:, 400].copy()
    body = a.copy()
    px_ = np.where(pump.any(0))[0]
    area = np.zeros((H, Wd), bool)
    area[26:72, px_.min() - 3:px_.max() + 1] = True                 # everything under the barrel in the pump's span
    ys, xs = np.where(area)
    body[ys, xs] = ref[ys]
    part = np.zeros_like(a)
    part[pump] = a[pump]
    save(body, 'shotgun_body')
    save(part, 'shotgun_pump')
    x0, x1 = xs.min(), xs.max()
    return dict(pump_u=[x0 / Wd, x1 / Wd], stroke_u=0.09)


def rpg():
    a = np.asarray(Image.open(W + 'rpg.png').convert('RGBA')).astype(float)
    H, Wd = a.shape[:2]
    cut = 546
    empty = a.copy()
    empty[:, cut:] = 0
    # the open front end of the tube gets a dark rim like the rest of the outline
    al0 = a[..., 3] > 128
    rows_ = np.where(al0[:, cut - 6])[0]
    y0, y1 = rows_.min(), rows_.max()
    ink = np.median(a[..., :3][(a[..., :3].max(-1) < 60) & al0], 0)
    empty[y0:y1 + 1, cut - 5:cut] = np.concatenate([ink, [255.0]])
    war = np.zeros_like(a)
    war[:, cut - 3:] = a[:, cut - 3:]
    save(empty, 'rpg_empty')
    save(war, 'rpg_warhead')
    al = a[..., 3] > 128
    col = np.where(al[:, cut - 4])[0]
    return dict(mouth_u=(cut - 2) / Wd, mouth_v=float((col.min() + col.max()) / 2 / H))


if __name__ == '__main__':
    import os
    os.makedirs(OUT, exist_ok=True)
    info = dict(shotgun=shotgun(), rpg=rpg())
    json.dump(info, open(OUT + 'parts.json', 'w'), indent=1)
    print(info)
