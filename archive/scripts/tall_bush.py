"""Cut the two tall bushes out of Gemini's sheet and shorten each to a 1x2-tile bush:
keep the pointy crown and the dark round-leaf base, drop the repeated middle."""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

shot1, shot2, outdir = sys.argv[1], sys.argv[2], sys.argv[3]
a = Image.open(shot1).convert('RGB'); b = Image.open(shot2).convert('RGB')
W, H, VH = 768, 1376, 944
sheet = Image.new('RGB', (W, H), 'white')
sheet.paste(b.crop((0, 0, W, VH)), (0, H - VH))
sheet.paste(a.crop((0, 0, W, VH)), (0, 0))
sheet.save(f'{outdir}/tall_bush_sheet.png')
im = np.asarray(sheet).astype(float)
mn = im.min(-1)

def cut(x0, x1):
    sub = mn[:, x0:x1] < 225
    sub = ndi.binary_closing(sub, np.ones((5, 5)))
    lab, n = ndi.label(sub)
    sizes = ndi.sum(sub, lab, range(1, n + 1))
    m = ndi.binary_fill_holes(lab == np.argmax(sizes) + 1)
    ring = ndi.binary_dilation(m, iterations=2)
    core = ndi.binary_erosion(m, iterations=1)
    alpha = np.clip((255 - mn[:, x0:x1]) / 110, 0, 1) * ring
    alpha[core] = 1
    rgb = im[:, x0:x1]
    a3 = alpha[..., None]
    rgb = np.where(a3 > 0.02, (rgb - (1 - a3) * 255) / np.maximum(a3, 0.02), 0)
    ys, xs = np.where(m)
    return np.clip(rgb, 0, 255), alpha, ys.min(), ys.max(), xs.min(), xs.max()

for name, (x0, x1) in (('a', (60, 384)), ('b', (384, 720))):
    rgb, al, top, bot, left, right = cut(x0, x1)
    width = right - left + 1
    base_h = int(bot - (842 - 8) + 1)          # dark lower tiers + leaf edge above them
    crown_h = int(round(2.1 * width)) - base_h  # make the whole bush ~1 : 2.1
    crown = slice(top - 3, top + crown_h + 10)
    base = slice(bot - base_h - 10, bot + 4)
    c_rgb, c_a = rgb[crown], al[crown]
    b_rgb, b_a = rgb[base], al[base]
    # blend the last 20 crown rows into the first 20 base rows
    k = 20
    t = np.linspace(0, 1, k)[:, None]
    mid_a = c_a[-k:] * (1 - t) + b_a[:k] * t
    mid_rgb = (c_rgb[-k:] * (c_a[-k:] * (1 - t))[..., None] + b_rgb[:k] * (b_a[:k] * t)[..., None]) / np.maximum(mid_a, 1e-3)[..., None]
    out_rgb = np.concatenate([c_rgb[:-k], mid_rgb, b_rgb[k:]])
    out_a = np.concatenate([c_a[:-k], mid_a, b_a[k:]])
    ys, xs = np.where(out_a > 0.02)
    out = np.dstack([out_rgb, out_a * 255])[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), 'RGBA').save(f'{outdir}/bush_tall_{name}.png')
    print(name, 'width', width, 'crown', crown_h, 'base', base_h, 'sprite', out.shape[1], 'x', out.shape[0])
