"""Map v4 fix-up on Gemini's render:
- bushes next to crates run under the crate (no gap): tall bushes slide in, wide bushes widen
- the long bottom hedge loses the inner lines between its 3 clumps (one bush)
Layers: floor -> bushes -> crates on top."""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, '/home/claude/scripts')
from v4_layers import load, classify

src, dst = sys.argv[1], sys.argv[2]
im, floor, diff = load(src)
H, W, _ = im.shape
obj, brown, green = classify(im, diff)


def disk(r):
    y, x = np.ogrid[-r:r + 1, -r:r + 1]
    return x * x + y * y <= r * r


# ---- crate layer masks (brown body + outline + dark bottom strip)
lab, n = ndi.label(ndi.binary_closing(brown, np.ones((7, 7))))
crate_masks = []
for i in range(1, n + 1):
    m = ndi.binary_fill_holes(lab == i)
    if m.sum() < 300:
        continue
    down = np.zeros((13, 1), bool); down[6:] = True  # grow 6 px downwards for the bottom strip
    m2 = ndi.binary_dilation(m, disk(4)) | ndi.binary_dilation(ndi.binary_dilation(m, down), disk(3))
    crate_masks.append(m2 & (diff > 6))
crate_all = np.any(crate_masks, axis=0)

# ---- bush layer masks
lab, n = ndi.label(ndi.binary_closing(green, np.ones((7, 7))))
bushes = []
for i in range(1, n + 1):
    m = lab == i
    if m.sum() < 300:
        continue
    mm = ndi.binary_dilation(m, disk(5)) & (diff > 6) & ~crate_all
    ys, xs = np.where(m)
    bushes.append(dict(mask=mm, x0=xs.min(), x1=xs.max(), y0=ys.min(), y1=ys.max()))


def layer(mask):
    """premultiplied RGBA float layer of the pixels under mask"""
    core = ndi.binary_erosion(mask, iterations=2)
    a = np.clip((diff - 4) / 40, 0, 1) * mask
    a[core] = 1.0
    a3 = a[..., None]
    rgb = np.where(a3 > 0.02, (im - (1 - a3) * floor) / np.maximum(a3, 0.02), 0)
    return np.dstack([np.clip(rgb, 0, 255) * a3, a])


def over(dst, lay):
    a = lay[..., 3:4]
    dst[...] = lay[..., :3] + dst * (1 - a)


def transform_x(lay, x0, x1, nx0, nx1):
    """map columns [x0,x1] of the layer onto [nx0,nx1] (shift or widen), linear resample"""
    out = np.zeros_like(lay)
    for x in range(max(0, int(nx0) - 2), min(W, int(nx1) + 3)):
        sx = x0 + (x - nx0) * (x1 - x0) / (nx1 - nx0)
        i0 = int(np.floor(sx)); f = sx - i0
        if 0 <= i0 < W - 1:
            out[:, x] = lay[:, i0] * (1 - f) + lay[:, i0 + 1] * f
    return out


TUCK = 9  # px a bush runs under its neighbouring crate
canvas = floor.copy()
for b in bushes:
    lay = layer(b['mask'])
    ys, xs = np.where(b['mask'])
    L, R = xs.min(), xs.max()
    # crates touching this bush on the left / right (same rows)
    rows = slice(b['y0'] + 10, b['y1'] - 10)
    left_c = [cm for cm in crate_masks if cm[rows, max(0, L - 12):L + 4].any()]
    right_c = [cm for cm in crate_masks if cm[rows, R - 4:min(W, R + 12)].any()]
    nL, nR = L, R
    if left_c:
        edge = max(np.where(cm[rows].any(0))[0].max() for cm in left_c)  # crate's right outer edge
        nL = edge - TUCK
    if right_c:
        edge = min(np.where(cm[rows].any(0))[0].min() for cm in right_c)  # crate's left outer edge
        nR = edge + TUCK
    if left_c and not right_c:
        nR = R + (nL - L)  # slide
    if right_c and not left_c:
        nL = L + (nR - R)
    if b['y1'] - b['y0'] < 90 and b['x1'] - b['x0'] > 300:
        # the long hedge: clone clean leaf strips over the two inner seams
        prem = lay.copy()
        ys_ = slice(930, 1035)
        for tgt, srcc in ((299, 390), (474, 420)):
            half = 24
            xs_ = np.arange(tgt - half, tgt + half + 1)
            P = lay[ys_, srcc - half:srcc + half + 1]   # clean patch
            T = lay[ys_, tgt - half:tgt + half + 1]     # seam area
            err = ((P - T) ** 2).sum(-1)
            hh, ww = err.shape

            def min_path(e):  # min-error vertical cut through e (rows x cols)
                cost = e.copy(); back = np.zeros_like(e, dtype=int)
                for y in range(1, e.shape[0]):
                    for x in range(e.shape[1]):
                        lo, hi = max(0, x - 1), min(e.shape[1], x + 2)
                        k = lo + int(np.argmin(cost[y - 1, lo:hi]))
                        cost[y, x] += cost[y - 1, k]; back[y, x] = k
                path = np.zeros(e.shape[0], int); path[-1] = int(np.argmin(cost[-1]))
                for y in range(e.shape[0] - 1, 0, -1):
                    path[y - 1] = back[y, path[y]]
                return path
            zone = 14  # width of each overlap zone
            pl = min_path(err[:, :zone])
            pr = min_path(err[:, ww - zone:]) + (ww - zone)
            out = T.copy()
            for y in range(hh):
                xx = np.arange(ww)
                w = np.clip(np.minimum(xx - pl[y] + 1, pr[y] - xx + 1) / 2.0, 0, 1)
                out[y] = P[y] * w[:, None] + T[y] * (1 - w[:, None])
            prem[ys_, tgt - half:tgt + half + 1] = out
        lay = prem
    if (nL, nR) != (L, R):
        lay = transform_x(lay, L, R, nL, nR)
    print('bush x %d-%d -> %d-%d  y %d-%d' % (L, R, nL, nR, b['y0'], b['y1']))
    over(canvas, lay)
for cm in crate_masks:
    over(canvas, layer(cm))
# a leaf outline left dangling above the hedge by the right seam cut
canvas[944:956, 457:469] = floor[944:956, 457:469]
# remove tiny floating specks left by the seam cuts
fd = np.abs(canvas - floor).max(-1) > 10
lab, n = ndi.label(fd, np.ones((3, 3)))
sizes = ndi.sum(fd, lab, range(1, n + 1))
for i, sz in enumerate(sizes, 1):
    if sz < 30:
        sel = ndi.binary_dilation(lab == i, iterations=1)
        canvas[sel] = floor[sel]
        print('removed speck', int(sz), 'px at', [int(v.mean()) for v in np.where(lab == i)])
Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8)).save(dst)
print('saved', dst)
