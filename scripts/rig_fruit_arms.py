"""Front-view walk cycle with ARMS: the rig_fruit walk (same body, legs, bob, lean and squash) plus two stick
arms drawn like the legs: the same dark colour, the same stroke thickness with its darker edge, an elbow
bend and a small round hand. The arms come out from behind the body at its sides and swing against the
lean of each step. Frames go to squished_assets/anim_arms/."""
import os
import sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

sys.path.insert(0, '/home/claude/scripts')
import rig_fruit as RF

OUT = '/home/claude/squished_assets/anim_arms'
os.makedirs(OUT, exist_ok=True)
NF = RF.NF
SS = 4
ARM_SCALE = 1.0      # arm length vs the default (legs); armed poses pass their own
# shoulder height as a share of the body (top of the round body -> bottom)
SHOULDER = {'cherry': 0.64, 'grape': 0.64, 'malina': 0.61, 'malina_mini': 0.61, 'tomato': 0.65,
            'potato': 0.55, 'avocado': 0.59}


def stroke_colours(leg):
    """centre and edge colour of a drawn leg stroke"""
    a = leg[..., 3] > 200
    dist = ndi.distance_transform_edt(a)
    rgb = leg[..., :3]
    centre = np.median(rgb[dist > 2.5], 0)
    edge = np.median(rgb[(dist > 0) & (dist <= 1.5) & (rgb.mean(-1) < 120)], 0)
    return tuple(int(v) for v in centre), tuple(int(v) for v in edge)


def draw_arms(size, arms, thick, c_in, c_edge, hand_r):
    """arms: list of (shoulder, elbow, hand) points in canvas px; returns an RGBA layer"""
    W, H = size
    img = Image.new('RGBA', (W * SS, H * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    w_out = thick * SS
    w_in = max(1.0, thick - 2.4) * SS
    for pts in arms:
        P = [(x * SS, y * SS) for x, y in pts]
        for col, w, hr in ((c_edge, w_out, hand_r * SS), (c_in, w_in, (hand_r - 1.2) * SS)):
            d.line(P, fill=col + (255,), width=int(round(w)), joint='curve')
            for x, y in P[:2]:
                d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=col + (255,))
            hx, hy = P[2]
            d.ellipse([hx - hr, hy - hr, hx + hr, hy + hr], fill=col + (255,))
    return img.resize((W, H), Image.LANCZOS)


def setup(name, spec, arm_scale=None):
    """everything that stays the same for every frame of one fruit"""
    full = RF.load(spec['full'])
    legs = [RF.load(n) for n in spec['legs']]
    thick = float(np.median([RF.leg_thickness(l) for l in legs]))
    body, hips, foot_y, body_bottom = RF.split_body(full, thick)
    sides = [RF.foot_side(l) for l in legs]
    if sides[0] > sides[1]:
        legs = legs[::-1]
    legL, legR = legs
    c_in, c_edge = stroke_colours(legL)
    bh, bw = body.shape[:2]
    if len(hips) != 2:
        hips = [(bw * 0.38, body_bottom), (bw * 0.62, body_bottom)]
    vis = foot_y - body_bottom
    body_img = RF.to_img(body)
    old_legs = RF.split_body.old_legs if len(RF.split_body.old_legs) == 2 else None

    # ---- the walk rig's leg fitting (unchanged from rig_fruit) ----
    def best_fit(leg_rgba, old_mask):
        L = leg_rgba[..., 3] > 128
        oy, ox = np.where(old_mask)
        best = None
        for ang in range(-12, 13, 2):
            Li = Image.fromarray((L * 255).astype(np.uint8)).rotate(ang, resample=Image.BILINEAR, expand=True)
            La = np.asarray(Li) > 127
            ly, lx = np.where(La)
            fdx = ox[oy >= oy.max() - 3].mean() - lx[ly >= ly.max() - 3].mean()
            fdy = oy.max() - ly.max()
            for ddx in range(-14, 15, 2):
                for ddy in range(-10, 11, 2):
                    dx, dy = int(round(fdx + ddx)), int(round(fdy + ddy))
                    X, Y = lx + dx, ly + dy
                    ok = (X >= 0) & (Y >= 0) & (X < old_mask.shape[1]) & (Y < old_mask.shape[0])
                    hit = old_mask[Y[ok], X[ok]].sum()
                    below = (Y >= oy.min())
                    extra = (below & ~(ok & old_mask[np.clip(Y, 0, old_mask.shape[0] - 1), np.clip(X, 0, old_mask.shape[1] - 1)])).sum()
                    score = hit - 0.6 * extra
                    if best is None or score > best[0]:
                        best = (score, ang, dx, dy, hit / max(1, old_mask.sum()))
        return best

    ox0, oy0 = RF.split_body.offset
    fitted = []
    for k, (leg, om) in enumerate(((legL, old_legs[0]), (legR, old_legs[1]))):
        f = best_fit(leg, om)
        ang, dx, dy = f[1], f[2] - ox0, f[3] - oy0
        limg = RF.to_img(leg).convert('RGBa').rotate(ang, resample=Image.BICUBIC, expand=True).convert('RGBA')
        la = np.asarray(limg)[..., 3] > 128
        ys, xs = np.where(la)
        hip_img = (hips[k][0] - dx, hips[k][1] - dy)
        fy = ys.max()
        foot_img = (xs[ys >= fy - 3].mean(), float(fy))
        P2 = 60
        big = Image.new('RGBA', (limg.width + 2 * P2, limg.height + 2 * P2), (0, 0, 0, 0))
        big.paste(limg, (P2, P2))
        fitted.append(dict(img=big, hip=(hip_img[0] + P2, hip_img[1] + P2), foot=(foot_img[0] + P2, foot_img[1] + P2)))

    # ---- shoulders: the round body's left and right edge at shoulder height ----
    a = body[..., 3] > 128
    core = ndi.binary_opening(a, RF.disk(max(3, int(thick))))
    lab, n = ndi.label(core)
    core = lab == (np.argmax(ndi.sum(core, lab, range(1, n + 1))) + 1)
    rows = np.where(core.any(1))[0]
    top = rows[0]
    ys_ = int(round(top + SHOULDER.get(name, 0.55) * (body_bottom - top)))
    xs_ = np.where(core[ys_])[0]
    inset = thick * 0.9
    shoulders = [(xs_.min() + inset, float(ys_)), (xs_.max() - inset, float(ys_))]
    core_h = body_bottom - top
    total = (ARM_SCALE if arm_scale is None else arm_scale) * max(1.05 * vis, 0.36 * core_h)
    L1, L2 = 0.52 * total, 0.48 * total
    hand_r = 0.78 * thick

    def edge_x(row, side):
        r_ = int(round(row))
        if r_ < 0 or r_ >= core.shape[0] or not core[r_].any():
            return None
        xr = np.where(core[r_])[0]
        return xr.min() if side < 0 else xr.max()

    def clear(P, side, gap):
        ex = edge_x(P[1], side)
        return True if ex is None else ((P[0] <= ex - gap) if side < 0 else (P[0] >= ex + gap))

    rest = []
    for k, side in ((0, -1), (1, 1)):
        S = np.array(shoulders[k])
        for a1 in range(30, 82, 2):
            v1 = np.array([side * np.sin(np.deg2rad(a1)), np.cos(np.deg2rad(a1))])
            if all(clear(S + L1 * f * v1, side, 0.45 * thick) for f in (0.85, 1.0)):
                break
        E = S + L1 * v1
        for a2 in range(8, 60, 2):
            v2 = np.array([side * np.sin(np.deg2rad(a2)), np.cos(np.deg2rad(a2))])
            if clear(E + L2 * 0.5 * v2, side, 0.5 * thick) and clear(E + L2 * v2, side, hand_r + 0.4 * thick):
                break
        rest.append((a1, a2))
    sym = (max(r_[0] for r_ in rest), max(r_[1] for r_ in rest))      # both arms alike
    rest = [sym, sym]
    reach = max(L1 * np.sin(np.deg2rad(min(88, r_[0] + 12))) + L2 * np.sin(np.deg2rad(min(88, r_[1] + 10))) for r_ in rest) \
        + hand_r + thick + max(0.0, bw * 0.06)
    lift_h = vis * 0.30
    bob = min(bh * 0.03, vis * 0.12)
    margin = 30
    W = int(bw * 1.25 + 2 * margin + 2 * reach)
    Hc = int(bh + vis + bob + lift_h + 2 * margin)
    return dict(name=name, body_img=body_img, body=body, fitted=fitted, hips=hips, vis=vis, bw=bw, bh=bh,
                body_bottom=body_bottom, core=core, top=top, core_h=core_h, shoulders=shoulders, L1=L1, L2=L2,
                thick=thick, hand_r=hand_r, c_in=c_in, c_edge=c_edge, rest=rest, lift_h=lift_h, bob=bob,
                tilt=5.0, shift=bw * 0.015, margin=margin, W=W, Hc=Hc)


def base(ctx, i, pad_x=0, pad_top=0):
    """frame i with the legs drawn; returns the canvas and what is needed to place the body and arms"""
    W, Hc = ctx['W'] + 2 * pad_x, ctx['Hc'] + pad_top
    ground = Hc - ctx['margin']
    cx = W / 2
    bw, vis, body_bottom = ctx['bw'], ctx['vis'], ctx['body_bottom']
    lift_h, bob = ctx['lift_h'], ctx['bob']
    t = i / NF
    s = np.sin(2 * np.pi * t)
    lift = [max(0.0, s) * lift_h, max(0.0, -s) * lift_h]
    up = abs(s) * bob
    sq = 0.025 * (abs(s) - 0.5) * 2
    sy_b, sx_b = 1 + sq, 1 - sq * 0.8
    ang = -ctx['tilt'] * s
    bx = cx - bw / 2 + ctx['shift'] * s
    by = ground - vis - body_bottom - up
    pivot = (bw / 2, body_bottom)
    tb, (ox, oy), fwd = RF.transform_body(ctx['body_img'], ang, sx_b, sy_b, pivot)
    canvas = Image.new('RGBA', (W, Hc), (0, 0, 0, 0))
    for k in range(2):
        hx, hy = fwd(*ctx['hips'][k])
        Hh = (hx + bx, hy + by)
        fl = ctx['fitted'][k]
        h0, f0 = fl['hip'], fl['foot']
        frac = lift[k] / lift_h if lift_h else 0
        kick = (-1 if k == 0 else 1) * frac * vis * 0.18
        F = (Hh[0] + (f0[0] - h0[0]) + kick, ground - lift[k])
        syl = (F[1] - Hh[1]) / (f0[1] - h0[1])
        kx = (F[0] - Hh[0] - (f0[0] - h0[0])) / (F[1] - Hh[1])
        aa, bb, cc = 1.0, -kx, h0[0] - Hh[0] + kx * Hh[1]
        dd, ee, ff = 0.0, 1.0 / syl, h0[1] - Hh[1] / syl
        lay = fl['img'].convert('RGBa').transform((W, Hc), Image.AFFINE, (aa, bb, cc, dd, ee, ff), resample=Image.BICUBIC).convert('RGBA')
        canvas.alpha_composite(lay)
    th = np.deg2rad(ang)
    R = np.array([[np.cos(th), np.sin(th)], [-np.sin(th), np.cos(th)]])
    shoulders = [np.array(fwd(*ctx['shoulders'][k])) + np.array([bx, by]) for k in range(2)]
    return dict(canvas=canvas, tb=tb, tb_pos=(bx + ox, by + oy), fwd=fwd, bx=bx, by=by, R=R, s=s,
                shoulders=shoulders, size=(W, Hc))


def put_body(b):
    RF.paste(b['canvas'], b['tb'], *b['tb_pos'])


def rest_arm(ctx, b, k, swing=0.0):
    side = -1 if k == 0 else 1
    S = b['shoulders'][k]
    a1 = np.deg2rad(ctx['rest'][k][0] + 10 * swing)
    a2 = np.deg2rad(ctx['rest'][k][1] + 7 * swing)
    v1 = b['R'] @ np.array([side * np.sin(a1), np.cos(a1)])
    v2 = b['R'] @ np.array([side * np.sin(a2), np.cos(a2)])
    E = S + ctx['L1'] * v1
    return [tuple(S), tuple(E), tuple(E + ctx['L2'] * v2)]


def render_walk(ctx, i):
    b = base(ctx, i)
    s = b['s']
    arms = [rest_arm(ctx, b, 0, s), rest_arm(ctx, b, 1, -s)]
    b['canvas'].alpha_composite(draw_arms(b['size'], arms, ctx['thick'], ctx['c_in'], ctx['c_edge'], ctx['hand_r']))
    put_body(b)
    return b['canvas']


def rig(name, spec):
    ctx = setup(name, spec)
    frames = [render_walk(ctx, i) for i in range(NF)]
    sheet = Image.new('RGBA', (frames[0].width * NF, frames[0].height), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        sheet.paste(f, (i * f.width, 0))
        f.save(f'{OUT}/{name}_walk_{i}.png')
    sheet.save(f'{OUT}/{name}_walk_sheet.png')
    print(name, 'frame', frames[0].size, 'thick', round(ctx['thick'], 1), 'arm', round(ctx['L1'] + ctx['L2']), 'rest angles', ctx['rest'])
    return frames


if __name__ == '__main__':
    for n in (sys.argv[1:] or list(RF.FRUITS)):
        rig(n, RF.FRUITS[n])
