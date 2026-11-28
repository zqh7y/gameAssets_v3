"""Rebuild the bushes that the map edge cuts off: join the intact inner half of the left
bush with the intact inner half of its mirrored twin, then place the whole bush back
inside the map (and its mirror on the right side)."""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

src, dst = sys.argv[1], sys.argv[2]
im = np.asarray(Image.open(src).convert('RGB')).astype(float)
H, W, _ = im.shape
CX0, CW, RY0, RH = -3.05, 59.55, 3.4, 59.6
cc = np.floor((np.arange(W) - CX0) / CW).astype(int)
rr = np.floor((np.arange(H) - RY0) / RH).astype(int)
par = (rr[:, None] + cc[None, :]) % 2
floor = np.where(par[..., None] == 0, 255.0, 247.0) * np.ones(3)
diff = np.abs(im - floor).max(-1)
MID = W / 2  # layout mirror axis


def comp_mask(x0, x1, y0, y1):
    m = np.zeros((H, W), bool)
    sub = diff[y0:y1, x0:x1] > 14
    sub = ndi.binary_closing(sub, np.ones((5, 5)))
    sub = ndi.binary_fill_holes(sub)
    lab, n = ndi.label(sub)
    sizes = ndi.sum(sub, lab, range(1, n + 1))
    m[y0:y1, x0:x1] = lab == (np.argmax(sizes) + 1)
    return m


def cutout(mask):
    """RGBA float layer (full canvas) of the object under mask, floor removed."""
    ring = ndi.binary_dilation(mask, iterations=2)
    core = ndi.binary_erosion(mask, iterations=2)
    a = np.clip((diff - 4) / 40, 0, 1) * ring
    a[core] = 1.0
    a3 = a[..., None]
    rgb = np.where(a3 > 0.02, (im - (1 - a3) * floor) / np.maximum(a3, 0.02), 0)
    return np.clip(rgb, 0, 255), a


def build_pair(boxL, boxR, centre_x, scale, left_edge):
    mL = comp_mask(*boxL)
    mR = comp_mask(*boxR)
    rgbL, aL = cutout(mL)
    rgbR, aR = cutout(mR)
    ys, xs = np.where(mL | mR)
    y0, y1 = ys.min() - 3, ys.max() + 4
    pad = 40
    cw = int(2 * (boxL[1] - centre_x) + 2 * pad)
    ch = y1 - y0
    canvas = np.zeros((ch, cw, 4))
    cx = cw / 2
    # right half from the left-side bush (its inner side is intact)
    for x in range(cw):
        sx_left = int(round(centre_x + (x - cx)))          # source x in left bush
        sx_right = int(round((W - centre_x) + (x - cx)))   # source x in right bush (its left half)
        t = np.clip((x - cx) / 12 + 0.5, 0, 1)             # 0 -> use right bush, 1 -> use left bush
        colL = (rgbL[y0:y1, sx_left], aL[y0:y1, sx_left]) if 0 <= sx_left < W else None
        colR = (rgbR[y0:y1, sx_right], aR[y0:y1, sx_right]) if 0 <= sx_right < W else None
        if colL is None and colR is None:
            continue
        if colL is None:
            t = 0.0
        if colR is None:
            t = 1.0
        rgb = np.zeros((ch, 3)); a = np.zeros(ch)
        if colL is not None:
            rgb += t * colL[0] * colL[1][:, None]; a += t * colL[1]
        if colR is not None:
            rgb += (1 - t) * colR[0] * colR[1][:, None]; a += (1 - t) * colR[1]
        canvas[:, x, :3] = rgb  # premultiplied
        canvas[:, x, 3] = a
    ys2, xs2 = np.where(canvas[..., 3] > 0.02)
    canvas = canvas[ys2.min():ys2.max() + 1, xs2.min():xs2.max() + 1]
    spr = Image.fromarray(np.clip(np.dstack([canvas[..., :3], canvas[..., 3:] * 255]), 0, 255).astype(np.uint8), 'RGBa')
    nw, nh = round(spr.width * scale), round(spr.height * scale)
    spr = spr.resize((nw, nh), Image.LANCZOS).convert('RGBA')
    bottom = ys.max() + 1
    return (mL | mR), spr, bottom, left_edge


jobs = [
    # (left box, right box, group centre x, scale, left edge)
    ((0, 150, 270, 440), (618, 768, 270, 440), 56.5, 0.88, 4),
    ((0, 150, 685, 855), (618, 768, 685, 855), 56.5, 0.88, 4),
    ((0, 140, 1050, 1150), (628, 768, 1050, 1150), 56.5, 0.97, 4),
]
out = im.copy()
pastes = []
for boxL, boxR, cxg, s, le in jobs:
    old, spr, bottom, left = build_pair(boxL, boxR, cxg, s, le)
    clear = ndi.binary_dilation(old, iterations=3)
    out[clear] = floor[clear]
    pastes.append((spr, bottom, left))
res = Image.fromarray(out.astype(np.uint8))
for spr, bottom, left in pastes:
    res.paste(spr, (left, bottom - spr.height), spr)
    mir = spr.transpose(Image.FLIP_LEFT_RIGHT)
    res.paste(mir, (W - left - mir.width, bottom - mir.height), mir)
    print('bush', spr.size, 'x', left, left + spr.width, 'y', bottom - spr.height, bottom)
res.save(dst)
print('saved', dst)
