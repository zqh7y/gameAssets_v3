"""Side-view 6-leg walk cycle for the ants.
Body (head, eyes, antennae, mandibles, crown, thorax, abdomen) = the drawn ant with its legs
taken off. Legs = black strokes drawn fresh each frame in the same thickness and colour,
attached where the drawn legs were, using the drawn legs as the rest pose.
Gait: tripods (near-front, far-middle, near-rear) and (far-front, near-middle, far-rear)
alternate; feet slide back on the ground while planted, then lift and swing forward."""
import os
import sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
sys.path.insert(0, '/home/claude/scripts')
import ant_body as AB

OUT = '/home/claude/squished_assets/anim'
os.makedirs(OUT, exist_ok=True)
NF = 8
SS = 4                       # supersampling for the legs
LEG_RGB = (17, 17, 17)

ANTS = {
    'ant_small':  dict(src='cherry_ant_01'),
    'ant_fast':   dict(src='potato_fastant_01', stride=0.46, lift=0.30),
    'ant_strong': dict(src='strong_queen_01', stride=0.30, lift=0.20),
    'ant_queen':  dict(src='strong_queen_03', stride=0.26, lift=0.18),
}


def leg_paths(legs_mask):
    """per drawn leg: hip (top point), foot (lowest point), knee (farthest skeleton point from
    the hip-foot line, signed), toe direction (-1 back / +1 forward)"""
    lab, n = ndi.label(legs_mask, np.ones((3, 3)))
    out = []
    for i in range(1, n + 1):
        m = lab == i
        if m.sum() < 40:
            continue
        yy, xx = np.where(m)
        top = yy.min()
        hip = np.array([xx[yy <= top + 2].mean(), float(top)])
        bot = yy.max()
        foot = np.array([xx[yy >= bot - 2].mean(), float(bot)])
        # centre line: mean x per row
        rows = np.arange(top, bot + 1)
        cx = np.array([xx[yy == r].mean() if (yy == r).any() else np.nan for r in rows])
        ok = ~np.isnan(cx)
        rows, cx = rows[ok], cx[ok]
        hf = foot - hip
        nrm = np.array([-hf[1], hf[0]]) / (np.linalg.norm(hf) + 1e-6)
        d = (cx - hip[0]) * nrm[0] + (rows - hip[1]) * nrm[1]
        k = int(np.argmax(np.abs(d)))
        knee = np.array([cx[k], float(rows[k])])
        # toe: where the lowest few rows sit relative to the rows just above
        low = xx[yy >= bot - 3].mean()
        above = xx[(yy >= bot - 14) & (yy < bot - 6)]
        toe = -1 if (len(above) and low < above.mean()) else 1
        out.append(dict(hip=hip, foot=foot, knee=knee, bend=float(np.sign(d[k]) or 1), toe=toe,
                        size=int(m.sum())))
    out.sort(key=lambda L: L['hip'][0])
    return out


def ik(h, f, a, b, bend_sign):
    """knee position for a two-segment leg from hip h to foot f (lengths a, b);
    bend_sign picks the side of the hip-foot line the knee is on"""
    v = f - h
    d = np.linalg.norm(v)
    d = min(max(d, abs(a - b) + 1e-3), a + b - 1e-3)
    u = v / (np.linalg.norm(v) + 1e-9)
    x = (a * a - b * b + d * d) / (2 * d)
    y = np.sqrt(max(a * a - x * x, 0))
    nrm = np.array([-u[1], u[0]])
    return h + u * x + nrm * y * bend_sign


def draw_leg(dr, pts, width):
    pts = [(p[0] * SS, p[1] * SS) for p in pts]
    w = width * SS
    dr.line(pts, fill=LEG_RGB + (255,), width=int(round(w)), joint='curve')
    r = w / 2
    for (x, y) in pts:
        dr.ellipse([x - r, y - r, x + r, y + r], fill=LEG_RGB + (255,))


def rig(name, spec):
    body, info = AB.split(spec['src'])
    from skimage.morphology import skeletonize
    dt = ndi.distance_transform_edt(info['legs'])
    t = float(2 * np.median(dt[skeletonize(info['legs'])])) * 0.95
    legs = leg_paths(info['legs'])
    assert len(legs) == 6, (name, len(legs))
    # near legs reach the real ground (lower feet); far legs have higher feet
    feet_y = np.array([L['foot'][1] for L in legs])
    order = np.argsort(feet_y)          # 3 highest feet = far side
    far = set(order[:3].tolist())
    for i, L in enumerate(legs):
        L['far'] = i in far
    near_idx = [i for i in range(6) if not legs[i]['far']]
    far_idx = [i for i in range(6) if legs[i]['far']]
    # rear / middle / front by hip x within each side
    near_idx.sort(key=lambda i: legs[i]['hip'][0])
    far_idx.sort(key=lambda i: legs[i]['hip'][0])
    role = {}
    for side, idx in (('near', near_idx), ('far', far_idx)):
        for j, i in enumerate(idx):
            role[i] = (side, ['rear', 'mid', 'front'][j])
    tripodA = {i for i, r in role.items() if r in (('near', 'front'), ('far', 'mid'), ('near', 'rear'))}

    # light paper specks next to the removed legs: if they touch the outside they become
    # transparent, if they are closed in by the body they become leg-black
    rgb = body[..., :3]
    lum = rgb.mean(-1)
    sat = rgb.max(-1) - rgb.min(-1)
    near = ndi.binary_dilation(info['legs'], iterations=14)
    paper = near & (lum > 120) & (sat < 60) & (body[..., 3] > 0)
    ext = body[..., 3] < 10
    lab_p, n_p = ndi.label(ndi.binary_dilation(paper, iterations=1) & (body[..., 3] > 0) & (lum > 60))
    for i in range(1, n_p + 1):
        m = lab_p == i
        if m.sum() > 300:
            continue
        if (ndi.binary_dilation(m, iterations=2) & ext).any():
            body[m, 3] = np.minimum(body[m, 3], np.clip((255 - lum[m]) / 235, 0, 1) * 255)
        else:
            body[m, 3] = 255
        body[m, :3] = LEG_RGB

    bh, bw = body.shape[:2]
    reach = np.mean([L['foot'][1] - L['hip'][1] for L in legs])
    S = spec.get('stride', 0.40) * reach
    LIFT = spec.get('lift', 0.26) * reach
    bob = max(1.0, 0.012 * bh)
    pad_x, pad_top, pad_bot = int(S), 6, int(LIFT * 0.2) + 6
    W = bw + 2 * pad_x
    H = bh + pad_top + pad_bot
    body_img = Image.fromarray(np.clip(body, 0, 255).astype(np.uint8), 'RGBA')
    frames = []
    for fi in range(NF):
        p = fi / NF
        up = bob * abs(np.sin(2 * np.pi * p))     # body rises a little twice per cycle
        ox, oy = pad_x, pad_top
        layers = {'far': Image.new('RGBA', (W * SS, H * SS), (0, 0, 0, 0)),
                  'near': Image.new('RGBA', (W * SS, H * SS), (0, 0, 0, 0))}
        for i, L in enumerate(legs):
            q = (p + (0.0 if i in tripodA else 0.5)) % 1.0
            rest = L['foot']
            if q < 0.5:                       # planted: slides backward
                fx = rest[0] + S / 2 - S * (q / 0.5)
                fy = rest[1]
            else:                             # swing: lifts and moves forward
                u = (q - 0.5) / 0.5
                fx = rest[0] - S / 2 + S * u
                fy = rest[1] - LIFT * np.sin(np.pi * u)
            hip = L['hip'] + np.array([0.0, -up])
            foot = np.array([fx, fy])
            # segment lengths from the drawn rest pose, a little slack so the knee bends
            a = np.linalg.norm(L['knee'] - L['hip'])
            b = np.linalg.norm(L['foot'] - L['knee'])
            straight = np.linalg.norm(L['foot'] - L['hip'])
            slack = max(1.0, (straight * 1.10) / (a + b))
            a, b = a * slack, b * slack
            knee = ik(hip, foot, a, b, L['bend'])
            toe_len = 0.11 * (a + b)
            toe = foot + np.array([L['toe'] * toe_len, 0.0])
            pts = [hip + (ox, oy), knee + (ox, oy), foot + (ox, oy), toe + (ox, oy)]
            draw_leg(ImageDraw.Draw(layers['far' if L['far'] else 'near']), pts, t)
        canvas = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        canvas.alpha_composite(layers['far'].resize((W, H), Image.LANCZOS))
        canvas.alpha_composite(body_img, (ox, int(round(oy - up))) if up == int(up) else (ox, oy))
        if up != int(up):   # sub-pixel bob
            shifted = body_img.transform(body_img.size, Image.AFFINE, (1, 0, 0, 0, 1, up - int(up)), resample=Image.BICUBIC)
            canvas = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            canvas.alpha_composite(layers['far'].resize((W, H), Image.LANCZOS))
            canvas.alpha_composite(shifted, (ox, oy - int(up)))
        canvas.alpha_composite(layers['near'].resize((W, H), Image.LANCZOS))
        frames.append(canvas)
    sheet = Image.new('RGBA', (W * NF, H), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        sheet.paste(f, (i * W, 0))
        f.save(f'{OUT}/{name}_walk_{i}.png')
    sheet.save(f'{OUT}/{name}_walk_sheet.png')
    print(name, 'frame', (W, H), 'leg t', t, 'reach', round(reach, 1), 'roles',
          [role[i] for i in range(6)], 'tripodA', sorted(tripodA))
    return frames


if __name__ == '__main__':
    names = sys.argv[1:] or list(ANTS)
    for n in names:
        rig(n, ANTS[n])
