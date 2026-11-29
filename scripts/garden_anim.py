"""Animate the garden background from its layers: clouds drift right and wrap around, grass, clovers and
flowers sway in a gentle wind wave. Makes a looping GIF preview and checks frame 0 against the original."""
import json
import sys
import numpy as np
import cv2
from PIL import Image

L = '/home/claude/squished_assets/side_area/layers'
OUT_GIF = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/squished_assets/side_area/garden_animated.gif'
GW = int(sys.argv[2]) if len(sys.argv) > 2 else 688
lay = json.load(open(f'{L}/layout.json'))
W, H = lay['width'], lay['height']


def load(f):
    a = np.asarray(Image.open(f'{L}/{f}').convert('RGBA')).astype(np.float32) / 255
    a[..., :3] *= a[..., 3:]
    return a


sky = np.asarray(Image.open(f'{L}/sky.png').convert('RGB')).astype(np.float32) / 255
back, plants, front = load('back.png'), load('plants.png'), load('front.png')
clouds = [(load(c['file']), c) for c in lay['clouds']]

T, N = 16.0, 200                      # 16 s loop, 200 frames = 12.5 fps
Y0, Y1 = 200, 594                     # rows that hold plants
YB, HT, A0 = 584.0, 350.0, 6.0        # ground line, sway height, sway at the top (px)
yy, xx = np.mgrid[Y0:Y1, 0:W].astype(np.float32)
hfac = np.clip((YB - yy) / HT, 0, 1) ** 1.5


def over(dst, spr, x, y):
    h, w = spr.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    s = spr[y0 - y:y1 - y, x0 - x:x1 - x]
    dst[y0:y1, x0:x1] = s[..., :3] + dst[y0:y1, x0:x1] * (1 - s[..., 3:])


def frame(t):
    f = sky.copy()
    for spr, c in clouds:
        P = W + c['w']
        x = (c['x'] + P * t / T + c['w']) % P - c['w']
        over(f, spr, int(round(x)), c['y'])
    f = back[..., :3] + f * (1 - back[..., 3:])
    wave = (0.7 * np.sin(2 * np.pi * 8 * t / T - 2 * np.pi * xx / 700) +
            0.3 * np.sin(2 * np.pi * 5 * t / T - 2 * np.pi * xx / 1100 + 1.3))
    dx = A0 * hfac * wave
    warped = cv2.remap(plants[Y0:Y1], xx - dx, yy - Y0, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    f[Y0:Y1] = warped[..., :3] + f[Y0:Y1] * (1 - warped[..., 3:])
    f = front[..., :3] + f * (1 - front[..., 3:])
    return np.clip(f * 255 + 0.5, 0, 255).astype(np.uint8)


if __name__ == '__main__':
    orig = np.asarray(Image.open('/home/claude/squished_assets/side_area/garden_area_v3_simple.png').convert('RGB')).astype(int)
    # check: with no motion the layers rebuild the picture
    A0_keep = A0
    A0 = 0.0
    hf = hfac.copy(); hfac[:] = 0
    still = frame(0.0)
    hfac[:] = hf
    A0 = A0_keep
    d = np.abs(still.astype(int) - orig)
    print('rebuild error: mean', round(float(d.mean()), 3), 'p99', float(np.percentile(d.max(-1), 99)), 'max', int(d.max()))
    Image.fromarray(frame(0.0)).save('/tmp/ga_f0.png')
    Image.fromarray(frame(T * 0.31)).save('/tmp/ga_f1.png')
    GH = int(round(H * GW / W))
    small = [Image.fromarray(frame(i * T / N)).resize((GW, GH), Image.LANCZOS) for i in range(N)]
    # palette: k-means over the colours of 8 frames, each colour weighted by the square root of how often it
    # appears, so small colourful things (flowers, mushroom) keep their own colours
    samp = np.concatenate([np.asarray(small[k * N // 8]).reshape(-1, 3) for k in range(8)]).astype(np.int32)
    key = (samp[:, 0] >> 2) * 4096 + (samp[:, 1] >> 2) * 64 + (samp[:, 2] >> 2)
    uk, inv, cnt = np.unique(key, return_inverse=True, return_counts=True)
    sums = np.zeros((len(uk), 3)); np.add.at(sums, inv, samp)
    cols = sums / cnt[:, None]
    reps = np.maximum(1, np.round(np.sqrt(cnt))).astype(int)
    data = np.repeat(cols, reps, axis=0).astype(np.float32)
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 40, 0.5)
    _, _, cen = cv2.kmeans(data, 255, None, crit, 2, cv2.KMEANS_PP_CENTERS)
    cen = np.clip(np.round(cen), 0, 255).astype(np.int32)
    # 6-bit lookup table: every colour -> nearest palette colour
    g6 = (np.arange(64) * 4 + 2).astype(np.int32)
    grid = np.stack(np.meshgrid(g6, g6, g6, indexing='ij'), -1).reshape(-1, 3)
    lut = np.empty(len(grid), np.uint8)
    for k0 in range(0, len(grid), 16384):
        d2 = ((grid[k0:k0 + 16384, None, :] - cen[None, :, :]) ** 2).sum(-1)
        lut[k0:k0 + 16384] = d2.argmin(1)
    def to_idx(img):
        a_ = np.asarray(img).astype(np.int32) >> 2
        return lut[a_[..., 0] * 4096 + a_[..., 1] * 64 + a_[..., 2]]
    q = [to_idx(f) for f in small]
    pal_list = [int(v) for v in cen.reshape(-1)]
    pal = pal_list + [0, 0, 0]
    pal_rgb = np.array(pal, np.int16).reshape(256, 3)
    out = []
    shown = None
    for i, a in enumerate(q):
        rgb = pal_rgb[a]
        if shown is None:
            b = a.copy()
            shown = rgb.copy()
        else:
            ch = np.abs(rgb - shown).max(-1) > 16
            b = np.where(ch, a, 255).astype(np.uint8)
            shown[ch] = rgb[ch]
        p_ = Image.fromarray(b.astype(np.uint8), 'P')
        p_.putpalette(pal)
        out.append(p_)
    out[0].save(OUT_GIF, save_all=True, append_images=out[1:], duration=int(1000 * T / N), loop=0,
                transparency=255, disposal=1, optimize=False)
    import os
    print('gif', OUT_GIF, (GW, GH), N, 'frames', round(os.path.getsize(OUT_GIF) / 1e6, 2), 'MB')
