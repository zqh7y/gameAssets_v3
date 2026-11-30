"""Cut a Gemini sheet laid out as a grid (cols x rows) into transparent PNGs, one per cell.

The white background connected to each cell's border becomes transparent; each piece is trimmed to its content.
usage: python3 cut_grid.py sheet.png outdir cols rows name1 name2 ...   (names in reading order)
env: WHITE (default 236): a pixel is background when all its channels are at least this
"""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

src, outdir, cols, rows = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
names = sys.argv[5:]
WHITE = int(os.environ.get('WHITE', '236'))
os.makedirs(outdir, exist_ok=True)
img = Image.open(src).convert('RGB')
a = np.asarray(img)
H, W, _ = a.shape
k = 0
for r in range(rows):
    for c in range(cols):
        x0, x1, y0, y1 = round(c * W / cols), round((c + 1) * W / cols), round(r * H / rows), round((r + 1) * H / rows)
        cell = a[y0:y1, x0:x1]
        white = cell.min(-1) >= WHITE
        lab, _ = ndi.label(white)
        border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
        bg = np.isin(lab, list(border))
        alpha = np.where(bg, 0, 255).astype(np.uint8)
        alpha = ndi.grey_erosion(alpha, size=1)
        rgba = np.dstack([cell, alpha])
        ys, xs = np.where(alpha > 0)
        if not len(xs):
            continue
        piece = Image.fromarray(rgba, 'RGBA').crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
        name = names[k] if k < len(names) else f'item_{k:02d}'
        piece.save(os.path.join(outdir, name + '.png'))
        print(name, piece.size)
        k += 1
