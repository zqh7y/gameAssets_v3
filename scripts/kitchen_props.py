"""Cut the kitchen's background props out as their own sprites, so they can move a little (nothing is redrawn):
the hanging shelf with its rope and dishes, the kettle's lid, the jam jar, the two salt and pepper shakers and the
fruit bowl. Each prop is found by its dark outline: everything enclosed by it, flood-filled from known background
points. The room behind each prop is filled in (only its border is ever seen, the props move 1-3 px), and under
the kettle lid a dark slit is painted, so a hopping lid shows the opening of the kettle.

Reads layers/room.png (the room from kitchen_layers.py) and writes layers/room_still.png, layers/prop_*.png and the
'props' entry of layers/layout.json."""
import json
import numpy as np
import cv2
from PIL import Image
from scipy import ndimage as ndi

L = '/home/claude/squished_assets/battle_area/kitchen/layers/'
OUTLINE = 125                 # object outlines are darker than this; grout lines and the board's wood are lighter
RIM = 5                       # an object's own outline: dark pixels within this distance of its inside

# name: box (x0, y0, x1, y1), extra background seeds, pivot (where it stands or hangs), borders that are background;
# the shelf hangs on a plain light wall, so a lighter outline limit works there and its dark plank is kept whole
PROPS = {
    'shelf': dict(box=(784, 0, 1376, 183), seeds=[(800, 40), (905, 15), (1040, 8), (1150, 4), (1265, 4), (1000, 175)],
                  pivot=(835, -420), borders='left,bottom', outline=155, own_lines_only=False),
    'kettle_lid': dict(box=(1108, 336, 1222, 404), seeds=[(1165, 342), (1112, 345), (1218, 345)],
                       pivot=(1163, 398), borders='left,right,top,bottom'),
    'jam': dict(box=(466, 394, 594, 532), seeds=[], pivot=(529, 514), borders='left,right,top,bottom'),
    'shaker_salt': dict(box=(626, 396, 689, 500), seeds=[], pivot=(661, 493), borders='left,right,top,bottom'),
    'shaker_pepper': dict(box=(704, 396, 768, 500), seeds=[], pivot=(731, 493), borders='left,right,top,bottom'),
    'bowl': dict(box=(22, 286, 360, 534), seeds=[], pivot=(190, 526), borders='left,right,top,bottom'),
}


def prop_mask(rgb, alpha, spec):
    x0, y0, x1, y1 = spec['box']
    reg = rgb[y0:y1, x0:x1]
    lum = reg.mean(-1)
    line = (lum < spec.get('outline', OUTLINE)) | (alpha[y0:y1, x0:x1] < 128)
    line = ndi.binary_dilation(line, iterations=1)                 # close hairline gaps in the soft outlines
    free = ~line
    lab, n = ndi.label(free)
    H, W = free.shape
    seed_labels = set()
    sides = spec['borders'].split(',')
    border = np.zeros((H, W), bool)
    if 'left' in sides:
        border[:, 0] = True
    if 'right' in sides:
        border[:, -1] = True
    if 'top' in sides:
        border[0, :] = True
    if 'bottom' in sides:
        border[-1, :] = True
    seed_labels |= set(np.unique(lab[border & free])) - {0}
    for sx, sy in spec['seeds']:
        lx, ly = sx - x0, sy - y0
        if 0 <= ly < H and 0 <= lx < W and lab[ly, lx]:
            seed_labels.add(lab[ly, lx])
    outside = np.isin(lab, list(seed_labels))
    inside_free = free & ~outside
    if spec.get('own_lines_only', True):
        # the object: its enclosed inside, plus the dark outline pixels that hug it (not other objects' lines nearby)
        inside = inside_free | (line & ndi.binary_dilation(inside_free, iterations=RIM))
    else:
        # on a plain light wall every dark pixel belongs to the object (the shelf's plank is dark wood)
        inside = ~outside
    # keep the biggest piece (and pieces touching it), drop specks
    li, ni = ndi.label(inside)
    if ni > 1:
        sizes = ndi.sum(inside, li, range(1, ni + 1))
        big = li == (np.argmax(sizes) + 1)
        near = ndi.binary_dilation(big, iterations=2)
        keep = np.zeros_like(inside)
        for j in range(1, ni + 1):
            m = li == j
            if (m & near).any() and sizes[j - 1] > 12:
                keep |= m
        inside = keep
    inside = ndi.binary_fill_holes(inside)
    full = np.zeros(rgb.shape[:2], bool)
    full[y0:y1, x0:x1] = inside
    return full


def main():
    room = np.asarray(Image.open(L + 'room.png').convert('RGBA')).astype(np.float64)
    rgb, alpha = room[..., :3], room[..., 3]
    still = np.clip(rgb, 0, 255).astype(np.uint8).copy()
    lay = json.load(open(L + 'layout.json'))
    props = []
    all_holes = np.zeros(alpha.shape, bool)
    gaps_all = np.zeros(alpha.shape, bool)
    shelf_hole = None
    for name, spec in PROPS.items():
        m = prop_mask(rgb, alpha, spec)
        ys, xs = np.where(m)
        x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        # soft edge: the outermost ring of the mask at half strength
        ring = m & ~ndi.binary_erosion(m, iterations=1)
        a = m.astype(np.float64)
        a[ring] = 0.6
        sprite = np.dstack([rgb, a * 255])[y0:y1, x0:x1]
        if name == 'shelf':
            # the shelf goes on past the right edge of the picture: repeat its last columns so a sway shows no gap
            sprite = np.concatenate([sprite, sprite[:, -2:-8:-1]], 1)
        Image.fromarray(np.clip(sprite, 0, 255).astype(np.uint8), 'RGBA').save(L + f'prop_{name}.png')
        props.append(dict(name=name, file=f'prop_{name}.png', x=int(x0), y=int(y0), pivot=list(spec['pivot'])))
        # narrow gaps between a prop's parts (between stacked plates, between fruits) are real background that
        # shows through the sprite: they keep their own pixels
        gaps = ndi.binary_closing(m, iterations=3) & ~m
        hole = ndi.binary_dilation(m, iterations=2) & ~gaps
        gaps_all |= gaps
        if name == 'shelf':
            shelf_hole = hole
        else:
            all_holes |= hole
        print(name, 'sprite', sprite.shape[1], 'x', sprite.shape[0], 'at', x0, y0)
    holes = all_holes & (alpha > 128)
    still = cv2.inpaint(still, holes.astype(np.uint8) * 255, 5, cv2.INPAINT_TELEA)
    # behind the shelf the wall is plain: fill it with a smooth wall estimate (no smeared copies of the dishes)
    x0, y0, x1, y1 = PROPS['shelf']['box']
    near = np.zeros(alpha.shape, bool)
    near[max(0, y0):y1 + 30, max(0, x0 - 30):x1] = True
    known = near & ~ndi.binary_dilation(shelf_hole, iterations=3) & (alpha > 128) & (rgb.mean(-1) > 150)
    w = known.astype(np.float64)
    num = np.stack([ndi.gaussian_filter(rgb[..., c] * w, 9) for c in range(3)], -1)
    den = ndi.gaussian_filter(w, 9)[..., None]
    wall = num / np.maximum(den, 1e-6)
    for sig in (25, 60):
        w2 = ndi.gaussian_filter(w, sig)[..., None]
        wide = np.stack([ndi.gaussian_filter(rgb[..., c] * w, sig) for c in range(3)], -1) / np.maximum(w2, 1e-6)
        t = np.clip((0.15 - den) / 0.15, 0, 1)
        wall = wall * (1 - t) + wide * t
        den = np.maximum(den, w2)
    sh = shelf_hole & (alpha > 128)
    still[sh] = np.clip(wall[sh], 0, 255).astype(np.uint8)
    # the opening under the kettle lid: dark, only inside the lid's own outline (hidden while the lid rests)
    lid = prop_mask(rgb, alpha, PROPS['kettle_lid'])
    bottom = np.zeros_like(lid)
    for x in np.where(lid.any(0))[0]:
        yb = np.where(lid[:, x])[0].max()
        bottom[max(0, yb - 8):yb - 1, x] = True
    bottom &= ndi.binary_erosion(lid, iterations=2)
    still[bottom] = (70, 52, 44)
    out = np.dstack([still, alpha.astype(np.uint8)])
    Image.fromarray(out, 'RGBA').save(L + 'room_still.png')
    lay['room_still'] = dict(file='room_still.png', x=0, y=0,
                             note='the room with every moving prop taken out; draw the props on top of it')
    lay['props'] = props
    json.dump(lay, open(L + 'layout.json', 'w'), indent=1)


if __name__ == '__main__':
    main()
