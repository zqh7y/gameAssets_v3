import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

src = sys.argv[1]
im = np.asarray(Image.open(src).convert('RGB')).astype(int)
H, W, _ = im.shape
CX0, CW = -3.05, 59.55
RY0, RH = 3.4, 59.6
xs = np.arange(W); ys = np.arange(H)
cc = np.floor((xs - CX0) / CW).astype(int)
rr = np.floor((ys - RY0) / RH).astype(int)
par = (rr[:, None] + cc[None, :]) % 2
light = im[par == 0].reshape(-1, 3); dark = im[par == 1].reshape(-1, 3)
Lc = np.median(light, 0); Dc = np.median(dark, 0)
print('light', Lc, 'dark', Dc)
floor = np.where(par[..., None] == 0, Lc, Dc)
diff = np.abs(im - floor).max(-1)
mask = diff > 14
mask = ndi.binary_opening(mask, np.ones((2, 2)))
lab, n = ndi.label(ndi.binary_closing(mask, np.ones((5, 5))))
objs = ndi.find_objects(lab)
for i, sl in enumerate(objs, 1):
    y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop
    area = (lab[sl] == i).sum()
    if area < 150:
        continue
    reg = im[sl][lab[sl] == i]
    g = (reg[:, 1] > reg[:, 0] + 25).mean()
    kind = 'bush' if g > 0.3 else 'other'
    print(i, kind, 'x', x0, x1, 'y', y0, y1, 'area', area)
# floor noise
cell = im[1253:1312, 120:170]
print('cell std', cell.std(axis=(0, 1)))
