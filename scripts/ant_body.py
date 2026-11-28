"""Take an ant pose from the sheet and remove its drawn legs (thin parts that reach down to the
ground), keeping head, eyes, antennae, mandibles, crown, thorax and abdomen."""
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

P = '/home/claude/squished_assets/parts/'


def disk(r):
    y, x = np.ogrid[-r:r + 1, -r:r + 1]
    return x * x + y * y <= r * r


def leg_thickness(a):
    """median width of thin black strokes in the lower part of the ant"""
    h = a.shape[0]
    ys = np.where(a.any(1))[0]
    y0, y1 = ys.min(), ys.max()
    widths = []
    for y in range(int(y1 - (y1 - y0) * 0.22), int(y1 - (y1 - y0) * 0.06)):
        row = a[y]
        xs = np.where(row)[0]
        if len(xs) == 0:
            continue
        # run lengths
        runs = np.split(xs, np.where(np.diff(xs) > 1)[0] + 1)
        widths += [len(r) for r in runs if 2 < len(r) < 40]
    return float(np.median(widths)) if widths else 8.0


def split(name):
    arr = np.asarray(Image.open(P + name + '.png').convert('RGBA')).astype(float)
    return split_arr(arr)


def split_arr(arr):
    a = arr[..., 3] > 128
    t = leg_thickness(a)
    r = max(3, int(np.ceil(t * 0.85)))
    core = ndi.binary_opening(a, disk(r))
    lab, n = ndi.label(core)
    sizes = ndi.sum(core, lab, range(1, n + 1))
    keep = np.zeros_like(core)
    for i, sz in enumerate(sizes, 1):
        if sz > 0.02 * a.sum():
            keep |= lab == i
    core = keep
    ys, xs = np.where(a)
    ground = ys.max()
    thin = a & ~ndi.binary_dilation(core, iterations=2)
    lab, n = ndi.label(thin, np.ones((3, 3)))
    legs = np.zeros_like(a)
    for i in range(1, n + 1):
        m = lab == i
        yy, xx = np.where(m)
        if yy.max() > ground - (ground - ys.min()) * 0.25 and m.sum() > 40:
            legs |= m
    body = arr.copy()
    outside = ~core
    rm = ndi.binary_dilation(legs, iterations=3, mask=outside)
    rm = ndi.binary_dilation(rm, iterations=1) & outside
    body[rm, 3] = 0
    core_y = np.where(core)[0]
    info = dict(thickness=t, ground=ground, core_bottom=core_y.max(), legs=legs, core=core)
    return body, info


if __name__ == '__main__':
    import sys
    out = []
    for n in sys.argv[1:]:
        body, info = split(n)
        print(n, 'thickness', info['thickness'], 'ground', info['ground'], 'core bottom', info['core_bottom'])
        img = Image.fromarray(np.clip(body, 0, 255).astype(np.uint8), 'RGBA')
        bg = Image.new('RGBA', img.size, (120, 200, 255, 255))
        bg.alpha_composite(img)
        out.append(bg)
    W = sum(o.width + 10 for o in out)
    H = max(o.height for o in out)
    c = Image.new('RGB', (W, H), (0, 0, 0))
    x = 0
    for o in out:
        c.paste(o.convert('RGB'), (x, 0))
        x += o.width + 10
    c.save('/tmp/ant_bodies.png')
    print(c.size)
