"""Split the approved kitchen battle area into layers that can move (the picture itself is not redrawn):

window   the glass (x 278-635, y 0-229) is cut out of the room; behind it a clean sky (the clouds removed and the
         sky filled in smoothly) and the two clouds as separate sprites. Each cloud was cut by the window frame, so
         it is completed by mirroring its own drawn half around its highest point.
basil    the basil leaves and stems as their own sprite (it sways from the soil line); the tiles behind it are
         filled in from the wall around it.
room     everything else, with a hole where the glass is and clean tiles where the basil was.

Writes squished_assets/battle_area/kitchen/layers/ and layout.json."""
import json
import os
import numpy as np
import cv2
from PIL import Image
from scipy import ndimage as ndi

K = '/home/claude/squished_assets/battle_area/kitchen/'
OUT = K + 'layers/'
GLASS = (278, 0, 636, 230)                 # x0, y0, x1, y1 (exclusive) of the window glass
BASIL_BOX = (790, 255, 952, 412)           # leaves and stems, above the pot rim
SOIL_Y = 408                               # the basil sways from here


def load():
    return np.asarray(Image.open(K + 'kitchen_area.png').convert('RGB')).astype(np.float64)


def smooth_fill(img, known, sigma):
    """normalized convolution: a smooth estimate of img from the known pixels only"""
    w = known.astype(np.float64)
    num = np.stack([ndi.gaussian_filter(img[..., c] * w, sigma) for c in range(3)], -1)
    den = ndi.gaussian_filter(w, sigma)[..., None]
    return num / np.maximum(den, 1e-6)


def window_layers(a):
    x0, y0, x1, y1 = GLASS
    g = a[y0:y1, x0:x1]
    lum = g.mean(-1)
    # the clouds' grey outlines: clearly darker than the sky around them
    rough = ndi.gaussian_filter(lum, 6)
    outline = lum < rough - 9
    outline = ndi.binary_dilation(outline, iterations=1)
    clouds = []
    for seed in ((330 - x0, 185 - y0), (585 - x0, 75 - y0)):
        free = ~outline
        lab, _ = ndi.label(free)
        region = lab == lab[seed[1], seed[0]]
        region = ndi.binary_fill_holes(region)
        body = ndi.binary_dilation(region, iterations=4) & (region | outline)    # the region plus its outline
        clouds.append(body)
    cloud_any = clouds[0] | clouds[1]
    known = ~ndi.binary_dilation(cloud_any, iterations=3)
    sky_model = smooth_fill(g, known, 18)
    w18 = ndi.gaussian_filter(known.astype(np.float64), 18)
    for sig in (40, 90):                              # where few sky pixels are near, use a wider look
        wide = smooth_fill(g, known, sig)
        t = np.clip((0.25 - w18) / 0.25, 0, 1)[..., None]
        sky_model = sky_model * (1 - t) + wide * t
        w18 = np.maximum(w18, ndi.gaussian_filter(known.astype(np.float64), sig))
    sky = np.where(known[..., None], g, sky_model)
    sky = cv2.GaussianBlur(sky.astype(np.float32), (0, 0), 1.2) * (~known[..., None]) + sky * known[..., None]
    sprites = []
    for k, body in enumerate(clouds):
        ys, xs = np.where(body)
        # soft edge: one ring outside the body, alpha by how far the pixel is from the sky towards the outline
        ring = ndi.binary_dilation(body, iterations=1) & ~body
        alpha = body.astype(np.float64)
        diff = np.abs(g - sky_model).max(-1)
        alpha[ring] = np.clip(diff[ring] / 40.0, 0, 1)
        rgba = np.dstack([g, alpha * 255])
        bx0, bx1 = xs.min(), xs.max() + 2
        by0, by1 = ys.min(), ys.max() + 2
        crop = rgba[by0:by1, bx0:bx1]
        cm = crop[..., 3] > 128
        tops = np.array([np.where(cm[:, i])[0].min() if cm[:, i].any() else 10 ** 6 for i in range(cm.shape[1])])
        peak = int(np.argmin(tops))
        if k == 0:      # the big cloud is cut on its left by the frame: mirror its right part around the peak
            right = crop[:, peak:]
            full = np.concatenate([right[:, :0:-1], right], 1)
            left_x = x0 + bx0 + peak - (right.shape[1] - 1)
        else:           # the small cloud is cut on its right: mirror its left part around the peak
            left = crop[:, :peak + 1]
            full = np.concatenate([left, left[:, -2::-1]], 1)
            left_x = x0 + bx0
        axis = right.shape[1] - 1 if k == 0 else peak
        # blend away the mirror line: a soft horizontal blur near the axis, only inside the cloud's light fill
        band = slice(max(0, axis - 12), min(full.shape[1], axis + 13))
        blur = np.stack([ndi.gaussian_filter1d(full[:, band, c], 4, axis=1) for c in range(3)], -1)
        inner = (full[:, band, 3] > 250) & (full[:, band, :3].mean(-1) > 215)
        inner = ndi.binary_erosion(inner, iterations=2)
        full[:, band, :3] = np.where(inner[..., None], blur, full[:, band, :3])
        sprites.append(dict(img=full, x=int(left_x), y=int(y0 + by0)))
    return sky, sprites


def basil_layer(a):
    bx0, by0, bx1, by1 = BASIL_BOX
    reg = a[by0:by1, bx0:bx1]
    r, g, b = reg[..., 0], reg[..., 1], reg[..., 2]
    lum = reg.mean(-1)
    leafy = ((g - b) > 40) & (g > r + 5)                 # leaf greens (the mint tiles are much bluer)
    dark = (lum < 120) & ((g - b) > 10) & (g >= r - 4)   # leaf outlines and stems (not the reddish soil)
    m = leafy | dark
    m = ndi.binary_opening(m, iterations=1) | dark
    lab, n = ndi.label(ndi.binary_dilation(m, iterations=2))
    sizes = ndi.sum(m, lab, range(1, n + 1))
    keep = lab == (np.argmax(sizes) + 1)
    m &= keep
    m = ndi.binary_closing(m, iterations=1)
    # soft edge from the outline darkness against the wall around it
    wall = smooth_fill(reg, ~ndi.binary_dilation(m, iterations=4), 6)
    ring = ndi.binary_dilation(m, iterations=1) & ~m
    alpha = m.astype(np.float64)
    alpha[ring] = np.clip(np.abs(reg - wall).max(-1)[ring] / 70.0, 0, 1)
    sprite = np.dstack([reg, alpha * 255])
    hole = ndi.binary_dilation(m, iterations=2)
    return sprite, hole


def main():
    os.makedirs(OUT, exist_ok=True)
    a = load()
    sky, clouds = window_layers(a)
    sprite, hole = basil_layer(a)
    x0, y0, x1, y1 = GLASS
    # room: the glass becomes transparent; the tiles behind the basil are filled in
    room = a.copy()
    bx0, by0, bx1, by1 = BASIL_BOX
    full_hole = np.zeros(a.shape[:2], bool)
    full_hole[by0:by1, bx0:bx1] = hole
    filled = cv2.inpaint(np.clip(a, 0, 255).astype(np.uint8), full_hole.astype(np.uint8) * 255, 5, cv2.INPAINT_TELEA)
    room[full_hole] = filled[full_hole]
    alpha = np.full(a.shape[:2], 255.0)
    alpha[y0:y1, x0:x1] = 0
    Image.fromarray(np.dstack([room, alpha]).astype(np.uint8), 'RGBA').save(OUT + 'room.png')
    Image.fromarray(np.clip(sky, 0, 255).astype(np.uint8), 'RGB').save(OUT + 'window_sky.png')
    for k, c in enumerate(clouds):
        Image.fromarray(np.clip(c['img'], 0, 255).astype(np.uint8), 'RGBA').save(OUT + f'cloud_{k}.png')
    Image.fromarray(np.clip(sprite, 0, 255).astype(np.uint8), 'RGBA').save(OUT + 'basil.png')
    layout = dict(
        size=[a.shape[1], a.shape[0]],
        order='window_sky, clouds, room, basil, steam, then the fighters',
        window_sky=dict(file='window_sky.png', x=x0, y=y0),
        window_glass=dict(x=x0, y=y0, w=x1 - x0, h=y1 - y0, note='clouds are only seen through this rectangle'),
        clouds=[dict(file=f'cloud_{k}.png', x=c['x'], y=c['y'], w=int(c['img'].shape[1])) for k, c in enumerate(clouds)],
        room=dict(file='room.png', x=0, y=0),
        basil=dict(file='basil.png', x=bx0, y=by0, soil_y=SOIL_Y),
        ground_y=668,
    )
    json.dump(layout, open(OUT + 'layout.json', 'w'), indent=1)
    print(json.dumps(layout, indent=1))


if __name__ == '__main__':
    main()
