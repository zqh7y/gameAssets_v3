"""Front-view walk cycle for a fruit/veggie built from its own art:
- body = the full character with its drawn legs taken off (stem/leaves kept)
- legs = the separate left/right leg pieces from the same sheet, drawn behind the body
Motion per frame: the legs take turns lifting, the body bobs up on each step, leans
over the standing leg and squashes a little when both feet are down."""
import os
import json
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

P = '/home/claude/squished_assets/parts/'
OUT = '/home/claude/squished_assets/anim'
os.makedirs(OUT, exist_ok=True)
NF = 8

FRUITS = {
    'cherry':      dict(full='cherry_ant_00', legs=['cherry_ant_04', 'cherry_ant_05']),
    'grape':       dict(full='grape_tomato_01', legs=['grape_tomato_08', 'grape_tomato_09']),
    'malina':      dict(full='malina_00', legs=['malina_05', 'malina_04']),
    'malina_mini': dict(full='malina_01', legs=['malina_09', 'malina_08']),
    'tomato':      dict(full='grape_tomato_00', legs=['grape_tomato_06', 'grape_tomato_07']),
    'potato':      dict(full='potato_fastant_00', legs=['potato_fastant_07', 'potato_fastant_08']),
    'avocado':     dict(full='avocado_00', legs=['avocado_08', 'avocado_09']),
}


def load(name):
    return np.asarray(Image.open(P + name + '.png').convert('RGBA')).astype(float)


def disk(r):
    y, x = np.ogrid[-r:r + 1, -r:r + 1]
    return x * x + y * y <= r * r


def leg_thickness(leg):
    a = leg[..., 3] > 128
    rows = np.where(a.any(1))[0]
    mid = rows[len(rows) // 4: len(rows) // 2]
    return float(np.median([a[y].sum() for y in mid]))


def foot_side(leg):
    """-1 if the foot points left, +1 if right"""
    a = leg[..., 3] > 128
    rows = np.where(a.any(1))[0]
    h = rows[-1] - rows[0]
    bot = a[rows[-1] - int(h * 0.08):rows[-1] + 1]
    above = a[rows[-1] - int(h * 0.30):rows[-1] - int(h * 0.12)]
    cb = np.where(bot.any(0))[0].mean()
    ca = np.where(above.any(0))[0].mean()
    return -1 if cb < ca else 1


def split_body(full, thick):
    """remove the drawn legs from the full character; return body RGBA, hip xs, foot y"""
    a = full[..., 3] > 128
    r = max(3, int(np.ceil(thick * 0.8)))
    core = ndi.binary_opening(a, disk(r))
    lab, n = ndi.label(core)
    sizes = ndi.sum(core, lab, range(1, n + 1))
    core = lab == (np.argmax(sizes) + 1)
    ys, xs = np.where(core)
    cy = ys.mean()
    body_bottom = ys.max()
    thin = a & ~ndi.binary_dilation(core, iterations=2)
    lab, n = ndi.label(thin, np.ones((3, 3)))
    legs = np.zeros_like(a)
    hips = []
    foot_y = 0
    for i in range(1, n + 1):
        m = lab == i
        yy, xx = np.where(m)
        if yy.mean() > cy and m.sum() > 30:
            legs |= m
            top = yy.min()
            hips.append((float(xx[yy <= top + 3].mean()), float(top)))
            foot_y = max(foot_y, yy.max())
    body = full.copy()
    # take the whole drawn leg away, including the last few px up to the body's outline
    # (grown only inside the non-body area so the outline itself stays)
    outside = ~core
    rm = ndi.binary_dilation(legs, iterations=4, mask=outside)
    rm = ndi.binary_dilation(rm, iterations=1) & outside
    body[rm, 3] = 0
    # faint leftovers (light anti-alias specks) right around the removed legs
    near = ndi.binary_dilation(rm, iterations=3) & outside & (body[..., 3] < 160)
    body[near, 3] = 0
    # white wedges that sat between a drawn leg and the body outline (filled in by the cut-out):
    # light pixel groups next to the leg area that touch the transparent outside
    lum = body[..., :3].mean(-1)
    light = (lum > 140) & (body[..., 3] > 0)
    ext = body[..., 3] < 10
    lab_l, n_l = ndi.label(light)
    zone = ndi.binary_dilation(rm, iterations=12)
    touch = ndi.binary_dilation(ext, iterations=2)
    for i in range(1, n_l + 1):
        m = lab_l == i
        if m.sum() < 400 and (m & zone).any() and (m & touch).any():
            body[ndi.binary_dilation(m, iterations=1) & ~core, 3] = 0
    # any leftover background-white (bright, grey-ish) pixels next to the old legs
    rgb = body[..., :3]
    sat = rgb.max(-1) - rgb.min(-1)
    bgwhite = (rgb.mean(-1) > 195) & (sat < 45) & (body[..., 3] > 0) & zone
    body[ndi.binary_dilation(bgwhite, iterations=1) & zone & ((rgb.mean(-1) > 150) | bgwhite), 3] = 0
    # grey pixels near the old legs are dark line mixed with the old white paper: make them
    # dark line with partial alpha, so whatever is behind (the new leg) shows through
    lum = rgb.mean(-1)
    sat = rgb.max(-1) - rgb.min(-1)
    zone2 = ndi.binary_dilation(rm, iterations=14)
    grey = (sat < 32) & zone2 & (body[..., 3] > 0)
    line = np.array([18.0, 12.0, 12.0])
    alpha_grey = np.clip((255.0 - lum) / 235.0, 0, 1) * 255.0
    body[grey, 3] = np.minimum(body[grey, 3], alpha_grey[grey])
    body[grey, :3] = line
    # trim the leftover fully transparent margin
    al = body[..., 3] > 8
    ys, xs = np.where(al)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    comps = []
    for i in range(1, n + 1):
        m = lab == i
        yy, xx = np.where(m)
        if yy.mean() > cy and m.sum() > 30:
            comps.append((xx.mean(), m))
    comps.sort(key=lambda c: c[0])
    split_body.old_legs = [c[1] for c in comps]     # full-image coords
    split_body.offset = (x0, y0)                   # body crop offset in the full image
    return body[y0:y1, x0:x1], [(h[0] - x0, h[1] - y0) for h in sorted(hips)], foot_y - y0, body_bottom - y0


def to_img(arr):
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGBA')


def paste(canvas, img, x, y):
    """alpha-composite img onto canvas (both PIL RGBA) at float position (subpixel via affine)"""
    ix, iy = int(np.floor(x)), int(np.floor(y))
    fx, fy = x - ix, y - iy
    if fx or fy:
        img = img.transform(img.size, Image.AFFINE, (1, 0, -fx, 0, 1, -fy), resample=Image.BICUBIC)
    canvas.alpha_composite(img, (ix, iy)) if ix >= 0 and iy >= 0 else canvas.paste(img, (ix, iy), img)


def transform_body(body_img, angle, sx, sy, pivot):
    """scale (sx, sy) and rotate (deg, + = counter-clockwise) around pivot; returns new image
    and the offset of its top-left relative to the old top-left, plus a point mapper"""
    w, h = body_img.size
    px, py = pivot
    big = Image.new('RGBA', (w * 2, h * 2), (0, 0, 0, 0))
    ox, oy = w // 2, h // 2
    big.paste(body_img, (ox, oy))
    th = np.deg2rad(angle)
    c, s = np.cos(th), np.sin(th)
    PX, PY = px + ox, py + oy
    # forward map: p' = P + R(S(p - P)); PIL wants the inverse
    M = np.array([[c * sx, s * sy], [-s * sx, c * sy]])
    Minv = np.linalg.inv(M)
    a, b = Minv[0]
    d, e = Minv[1]
    cc = PX - (a * PX + b * PY)
    f = PY - (d * PX + e * PY)
    out = big.convert('RGBa').transform(big.size, Image.AFFINE, (a, b, cc, d, e, f), resample=Image.BICUBIC).convert('RGBA')

    def fwd(x, y):
        v = M @ np.array([x - px, y - py])
        return px + v[0], py + v[1]
    return out, (-ox, -oy), fwd


def rig(name, spec, scale=1.0):
    full = load(spec['full'])
    legs = [load(n) for n in spec['legs']]
    thick = np.median([leg_thickness(l) for l in legs])
    body, hips, foot_y, body_bottom = split_body(full, thick)
    sides = [foot_side(l) for l in legs]
    if sides[0] > sides[1]:
        legs = legs[::-1]
    legL, legR = legs
    bh, bw = body.shape[:2]
    if len(hips) != 2:
        hips = [(bw * 0.38, body_bottom), (bw * 0.62, body_bottom)]
    vis = foot_y - body_bottom               # visible leg length in the drawing
    body_img = to_img(body)
    leg_imgs = [to_img(legL), to_img(legR)]

    def leg_geom(l):
        # x where the leg comes out of the body in the standing pose (vis px above the foot)
        a = l[..., 3] > 128
        ys, xs = np.where(a)
        fy = ys.max()
        jy = int(round(fy - vis))
        rows = [y for y in range(jy - 2, jy + 3) if a[y].any()]
        jx = float(np.mean([np.where(a[y])[0].mean() for y in rows])) if rows else xs[ys <= ys.min() + 4].mean()
        return jx, fy
    geoms = [leg_geom(legL), leg_geom(legR)]
    old_legs = split_body.old_legs if len(split_body.old_legs) == 2 else None

    def best_fit(leg_rgba, old_mask):
        # search shift + small rotation so the leg piece covers the drawn leg best
        L = leg_rgba[..., 3] > 128
        oy, ox = np.where(old_mask)
        best = None
        for ang in range(-12, 13, 2):
            Li = Image.fromarray((L * 255).astype(np.uint8)).rotate(ang, resample=Image.BILINEAR, expand=True)
            La = np.asarray(Li) > 127
            ly, lx = np.where(La)
            # align feet (lowest points) first, then search around
            fdx = ox[oy >= oy.max() - 3].mean() - lx[ly >= ly.max() - 3].mean()
            fdy = oy.max() - ly.max()
            for ddx in range(-14, 15, 2):
                for ddy in range(-10, 11, 2):
                    dx, dy = int(round(fdx + ddx)), int(round(fdy + ddy))
                    X, Y = lx + dx, ly + dy
                    ok = (X >= 0) & (Y >= 0) & (X < old_mask.shape[1]) & (Y < old_mask.shape[0])
                    hit = old_mask[Y[ok], X[ok]].sum()
                    # count only the leg part below the old leg's top (the rest hides behind the body)
                    below = (Y >= oy.min())
                    extra = (below & ~(ok & np.pad(old_mask, 0)[np.clip(Y, 0, old_mask.shape[0] - 1), np.clip(X, 0, old_mask.shape[1] - 1)])).sum()
                    score = hit - 0.6 * extra
                    if best is None or score > best[0]:
                        best = (score, ang, dx, dy, hit / max(1, old_mask.sum()))
        return best

    fits = None
    if old_legs is not None:
        ox0, oy0 = split_body.offset
        fits = []
        for leg, om in ((legL, old_legs[0]), (legR, old_legs[1])):
            f = best_fit(leg, om)
            fits.append((f[0], f[1], f[2] - ox0, f[3] - oy0, f[4]))   # -> body coords
        print(name, 'leg fit (angle, dx, dy, cover):', [(f[1], f[2], f[3], round(f[4], 2)) for f in fits])
    fitted = None
    if fits is not None:
        fitted = []
        for k, leg in enumerate((legL, legR)):
            ang, dx, dy = fits[k][1], fits[k][2], fits[k][3]
            limg = to_img(leg).convert('RGBa').rotate(ang, resample=Image.BICUBIC, expand=True).convert('RGBA')
            la = np.asarray(limg)[..., 3] > 128
            ys, xs = np.where(la)
            hip_img = (hips[k][0] - dx, hips[k][1] - dy)            # old leg top in leg-image coords
            fy = ys.max()
            foot_img = (xs[ys >= fy - 3].mean(), float(fy))
            # pad so shearing/scaling never clips
            P2 = 60
            big = Image.new('RGBA', (limg.width + 2 * P2, limg.height + 2 * P2), (0, 0, 0, 0))
            big.paste(limg, (P2, P2))
            fitted.append(dict(img=big, hip=(hip_img[0] + P2, hip_img[1] + P2), foot=(foot_img[0] + P2, foot_img[1] + P2)))
    PADL = 40
    def padded(l):
        h, w = l.shape[:2]
        out = np.zeros((h + 2 * PADL, w + 2 * PADL, 4))
        out[PADL:PADL + h, PADL:PADL + w] = l
        return out
    legs_pad = [padded(legL), padded(legR)]
    leg_imgs = [to_img(l) for l in legs_pad]
    legs_arr = [l[..., 3] > 128 for l in legs_pad]
    tops_x = [g[0] + PADL for g in geoms]
    lift_h = vis * 0.30
    bob = min(bh * 0.03, vis * 0.12)
    tilt = 5.0
    shift = bw * 0.015
    margin = 30
    W = int(bw * 1.25 + 2 * margin)
    Hc = int(bh + vis + bob + lift_h + 2 * margin)
    ground = Hc - margin
    cx = W / 2
    frames = []
    for i in range(NF):
        t = i / NF
        s = np.sin(2 * np.pi * t)
        lift = [max(0.0, s) * lift_h, max(0.0, -s) * lift_h]
        up = abs(s) * bob
        sq = 0.025 * (abs(s) - 0.5) * 2          # +stretch when one foot is up, squash on contact
        sy, sx = 1 + sq, 1 - sq * 0.8
        ang = -tilt * s                          # lean over the standing leg
        dx = shift * s
        bx = cx - bw / 2 + dx                    # body top-left in canvas
        by = ground - vis - body_bottom - up
        pivot = (bw / 2, body_bottom)
        tb, (ox, oy), fwd = transform_body(body_img, ang, sx, sy, pivot)
        canvas = Image.new('RGBA', (W, Hc), (0, 0, 0, 0))
        for k in range(2):
            hx, hy = fwd(hips[k][0], hips[k][1])
            H = (hx + bx, hy + by)                          # hip on the canvas, moves with the body
            fl = fitted[k]
            h0, f0 = fl['hip'], fl['foot']
            frac = lift[k] / lift_h if lift_h else 0
            kick = (-1 if k == 0 else 1) * frac * vis * 0.18   # lifted foot swings out a little
            F = (H[0] + (f0[0] - h0[0]) + kick, ground - lift[k])
            sy = (F[1] - H[1]) / (f0[1] - h0[1])
            kx = (F[0] - H[0] - (f0[0] - h0[0])) / (F[1] - H[1])
            # inverse map for PIL: output (X, Y) -> leg image (x, y)
            #   y = h0y + (Y - Hy) / sy ;  x = h0x + (X - Hx) - kx * (Y - Hy)
            a, b, c = 1.0, -kx, h0[0] - H[0] + kx * H[1]
            d, e, f = 0.0, 1.0 / sy, h0[1] - H[1] / sy
            lay = fl['img'].convert('RGBa').transform((W, Hc), Image.AFFINE, (a, b, c, d, e, f), resample=Image.BICUBIC).convert('RGBA')
            canvas.alpha_composite(lay)
        paste(canvas, tb, bx + ox, by + oy)
        frames.append(canvas)
    if scale != 1.0:
        frames = [f.resize((int(f.width * scale), int(f.height * scale)), Image.LANCZOS) for f in frames]
    sheet = Image.new('RGBA', (frames[0].width * NF, frames[0].height), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        sheet.paste(f, (i * f.width, 0))
    sheet.save(f'{OUT}/{name}_walk_sheet.png')
    for i, f in enumerate(frames):
        f.save(f'{OUT}/{name}_walk_{i}.png')
    print(name, 'frame', frames[0].size, 'hips', [(round(h[0]), round(h[1])) for h in hips], 'bb', body_bottom, 'vis', vis, 'thick', thick)
    return frames


if __name__ == '__main__':
    import sys
    names = sys.argv[1:] or list(FRUITS)
    for n in names:
        rig(n, FRUITS[n])
