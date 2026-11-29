"""GIF writer with a good global palette (k-means, each colour weighted by the square root of how often it appears,
so small bright things keep their colours) and delta frames (only changed pixels are stored)."""
import numpy as np
import cv2
from PIL import Image


def save_gif(frames, path, duration, thr=12, samples=8):
    arr = [np.asarray(f.convert('RGB')) for f in frames]
    N = len(arr)
    samp = np.concatenate([arr[k * N // samples].reshape(-1, 3) for k in range(samples)]).astype(np.int32)
    key = (samp[:, 0] >> 2) * 4096 + (samp[:, 1] >> 2) * 64 + (samp[:, 2] >> 2)
    uk, inv, cnt = np.unique(key, return_inverse=True, return_counts=True)
    sums = np.zeros((len(uk), 3))
    np.add.at(sums, inv, samp)
    cols = sums / cnt[:, None]
    reps = np.maximum(1, np.round(np.sqrt(cnt))).astype(int)
    data = np.repeat(cols, reps, axis=0).astype(np.float32)
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 40, 0.5)
    _, _, cen = cv2.kmeans(data, 255, None, crit, 2, cv2.KMEANS_PP_CENTERS)
    cen = np.clip(np.round(cen), 0, 255).astype(np.int32)
    g6 = (np.arange(64) * 4 + 2).astype(np.int32)
    grid = np.stack(np.meshgrid(g6, g6, g6, indexing='ij'), -1).reshape(-1, 3)
    lut = np.empty(len(grid), np.uint8)
    for k0 in range(0, len(grid), 16384):
        d2 = ((grid[k0:k0 + 16384, None, :] - cen[None, :, :]) ** 2).sum(-1)
        lut[k0:k0 + 16384] = d2.argmin(1)
    pal = [int(v) for v in cen.reshape(-1)] + [0, 0, 0]
    pal_rgb = np.array(pal, np.int16).reshape(256, 3)
    out, shown = [], None
    for a_ in arr:
        a6 = a_.astype(np.int32) >> 2
        q = lut[a6[..., 0] * 4096 + a6[..., 1] * 64 + a6[..., 2]]
        rgb = pal_rgb[q]
        if shown is None:
            b = q.copy()
            shown = rgb.copy()
        else:
            ch = np.abs(rgb - shown).max(-1) > thr
            b = np.where(ch, q, 255).astype(np.uint8)
            shown[ch] = rgb[ch]
        p_ = Image.fromarray(b.astype(np.uint8), 'P')
        p_.putpalette(pal)
        out.append(p_)
    out[0].save(path, save_all=True, append_images=out[1:], duration=duration, loop=0, transparency=255,
                disposal=1, optimize=False)
