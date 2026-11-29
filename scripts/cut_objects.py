"""Cut the Gemini object sheet (white background) into transparent PNGs: pond, mushroom, log / boulder, rock, sugar."""
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

src, outdir = sys.argv[1], sys.argv[2]
names = sys.argv[3].split(',') if len(sys.argv) > 3 else ['pond', 'mushroom', 'log', 'boulder', 'rock', 'sugar']
a = np.asarray(Image.open(src).convert('RGB')).astype(np.int16)
H, W, _ = a.shape
mn = a.min(-1)
ink = mn < 225
lab, n = ndi.label(ndi.binary_dilation(ink, iterations=6))
comps = []
for i, sl in enumerate(ndi.find_objects(lab), 1):
    area = int((lab[sl] == i).sum())
    if area < 3000:
        continue
    comps.append((sl, i, area))
NROWS = int(os.environ.get('ROWS', '2'))
SORT_BY_LABEL = os.environ.get('SORT') == 'label'
if SORT_BY_LABEL:
    comps.sort(key=lambda c: c[1])
else:
    comps.sort(key=lambda c: (int(((c[0][0].start + c[0][0].stop) / 2) // (H / NROWS)), (c[0][1].start + c[0][1].stop) / 2))
print('found', len(comps))
for (sl, i, area), name in zip(comps, names):
    pad = 4
    y0, y1 = max(0, sl[0].start - pad), min(H, sl[0].stop + pad)
    x0, x1 = max(0, sl[1].start - pad), min(W, sl[1].stop + pad)
    crop = a[y0:y1, x0:x1].copy()
    m = crop.min(-1)
    whiteish = m >= 236
    l2, n2 = ndi.label(whiteish)
    border = set(np.unique(np.concatenate([l2[0], l2[-1], l2[:, 0], l2[:, -1]]))) - {0}
    bg = np.isin(l2, list(border))
    # keep only the object's own blob (drop specks of other objects at the crop edges)
    obj = ~bg
    lo, no = ndi.label(obj)
    if no > 1:
        sizes = ndi.sum(obj, lo, range(1, no + 1))
        main = lo == (np.argmax(sizes) + 1)
        kn = int(os.environ.get('KEEP_NEAR', '0'))
        near_main = ndi.binary_dilation(main, iterations=kn) if kn > 0 else main   # iterations=0 would grow forever
        keep = main.copy()
        for j in range(1, no + 1):
            m_ = lo == j
            if sizes[j - 1] >= 6 and (m_ & near_main).any():
                keep |= m_
        keep = ndi.binary_fill_holes(keep)
        bg = ~keep
    near = ndi.binary_dilation(bg, iterations=2) & ~bg
    alpha = np.full(m.shape, 255.0)
    alpha[bg] = 0
    alpha[near] = np.minimum(alpha[near], np.clip((255 - m[near]) / (255 - 140), 0, 1) * 255)
    rgb = crop.astype(np.float64)
    edge = (alpha > 0) & (alpha < 250)
    rgb[edge] *= 0.45
    ys, xs = np.where(alpha > 8)
    out = np.dstack([np.clip(rgb, 0, 255), alpha])[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    Image.fromarray(out.astype(np.uint8), 'RGBA').save(f'{outdir}/{name}.png')
    print(name, out.shape[1], 'x', out.shape[0])
