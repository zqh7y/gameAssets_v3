"""Prototype: each fruit standing and holding a weapon in its stick arms.
Two-handed weapons are held low in front of the body (below the eyes), the left hand on the rear grip and the
right hand on the front grip; one-handed items are held out or up in the right hand while the left arm hangs.
Arms reach their grips with a bent elbow (two-bone IK, elbows pointing outward). Layering: arms that reach
across the body are drawn over it, the weapon over the arms, and the gripping hands over the weapon."""
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

sys.path.insert(0, '/home/claude/scripts')
import rig_fruit as RF
import rig_fruit_arms as RA

WD = '/home/claude/squished_assets/weapons'
OUT = WD + '/held'
os.makedirs(OUT, exist_ok=True)

# w = weapon width as a share of the body width; ang = turn in degrees, counter-clockwise on screen
WEAPONS = {
    'seed_shotgun':  dict(two=True, w=1.25, grips=[(0.14, 0.72), (0.62, 0.50)], ang=6),
    'squirt_gun':    dict(two=False, w=0.72, grip=(0.17, 0.70), ang=6, target=(0.74, 0.16)),
    'spud_cannon':   dict(two=False, w=0.90, grip=(0.10, 0.78), ang=6, target=(0.72, 0.16)),
    'ketchup':       dict(two=False, w=0.90, grip=(0.07, 0.55), ang=-10, target=(0.98, 0.10)),
    'pit_ball':      dict(two=False, w=0.48, grip=(0.50, 0.95), ang=0, target=(0.66, 0.34)),
    'cherry_bomb':   dict(two=False, w=0.45, grip=(0.45, 0.93), ang=0, target=(0.50, -0.62)),
    'fly_swatter':   dict(two=False, w=1.35, grip=(0.11, 0.52), ang=50, target=(0.78, -0.18)),
    'magnifier':     dict(two=False, w=0.80, grip=(0.10, 0.88), ang=0, target=(0.78, -0.05)),
    'pepper_shaker': dict(two=False, w=0.50, grip=(0.35, 0.60), ang=-25, target=(0.78, -0.25)),
    'ak47':          dict(two=True, w=1.45, grips=[(0.30, 0.53), (0.68, 0.30)], ang=2, reach_hold=True, eye_margin=0.02, bend_w=1.5),
    'm4a1':          dict(two=True, w=1.40, grips=[(0.29, 0.56), (0.64, 0.36)], ang=2, reach_hold=True, eye_margin=0.02, bend_w=1.5),
    'shotgun':       dict(two=True, w=1.35, grips=[(0.30, 0.41), (0.78, 0.28)], ang=6, reach_hold=True, y=0.76),
    'pistol':        dict(two=False, w=0.42, grip=(0.24, 0.68), ang=6, target=(0.78, 0.14)),
    'uzi':           dict(two=False, w=0.62, grip=(0.38, 0.50), ang=6, target=(0.76, 0.14)),
    'rpg':           dict(two=True, w=1.70, grips=[(0.43, 0.72), (0.54, 0.78)], ang=4, reach_hold=True, y=0.70, near_under=True),
    'sniper':        dict(two=True, w=1.45, grips=[(0.28, 0.52), (0.62, 0.47)], ang=0, scope_eye=True, scope_reach=True),
}
MATCH_OUTLINE = os.environ.get('MATCH_OUTLINE', '1') == '1'
REACH = 0.93          # a hand may be at most this share of the arm's full length from its shoulder
EYE_MARGIN = 0.04     # over the face, the gun stays this share of the body height below the eyes
BEND_FROM = 0.85      # arms stretched past this share of their length count as stiff and are avoided
BEND_W = 6.0          # how strongly stiff arms are avoided
ARMED_ARM_SCALE = 1.20   # two-handed guns: arms 20% longer than the walking ones, so both hands really reach
OUTLINE_SHARE = 0.85            # the weapon's outer line ends up at this share of the character's line


def ring_thickness(rgba, rows, thr=60):
    """median width of the black outline, measured inward from the left and right silhouette edge"""
    al = rgba[..., 3] > 128
    lum = rgba[..., :3].max(-1)
    runs = []
    for y in rows:
        xs = np.where(al[y])[0]
        if len(xs) < 10:
            continue
        for x0, step in ((xs.min(), 1), (xs.max(), -1)):
            k = 0
            while 0 <= x0 + k * step < al.shape[1] and al[y, x0 + k * step] and lum[y, x0 + k * step] < thr:
                k += 1
            if 1 <= k < 30:
                runs.append(k)
    return float(np.median(runs)) if runs else None


def add_stroke(img, px, pts):
    """thicken the outer outline by px (drawn behind the weapon in its own outline colour)"""
    if px < 0.6:
        return img, pts
    pad = int(np.ceil(px)) + 2
    a = np.asarray(img).astype(float)
    a = np.pad(a, ((pad, pad), (pad, pad), (0, 0)))
    al = a[..., 3] / 255.0
    rgb = a[..., :3]
    edge = (al > 0.6) & ndi.binary_dilation(al < 0.5, iterations=2) & (rgb.max(-1) < 70)
    col = np.median(rgb[edge], 0) if edge.sum() > 10 else np.array([26.0, 26.0, 26.0])
    dist = ndi.distance_transform_edt(al < 0.5)
    ring = np.clip(px + 0.5 - dist, 0, 1)
    out_a = al + ring * (1 - al)
    out_rgb = (rgb * al[..., None] + col * (ring * (1 - al))[..., None]) / np.maximum(out_a[..., None], 1e-4)
    out = Image.fromarray(np.dstack([np.clip(out_rgb, 0, 255), out_a * 255]).astype(np.uint8), 'RGBA')
    return out, [(x + pad, y + pad) for x, y in pts]


def premul_rotate(img, ang):
    return img.convert('RGBa').rotate(ang, resample=Image.BICUBIC, expand=True).convert('RGBA')


def rot_point(p, size, new_size, ang):
    """where point p of an image lands after PIL rotate(ang, expand=True)"""
    th = np.deg2rad(ang)
    dx, dy = p[0] - size[0] / 2, p[1] - size[1] / 2
    return (new_size[0] / 2 + dx * np.cos(th) + dy * np.sin(th),
            new_size[1] / 2 - dx * np.sin(th) + dy * np.cos(th))


def prepare(wname, scale_w, spec=None):
    spec = spec or WEAPONS[wname]
    img = Image.open(f'{WD}/{wname}.png').convert('RGBA')
    k = scale_w / img.width
    img = img.resize((max(1, int(round(img.width * k))), max(1, int(round(img.height * k)))), Image.LANCZOS)
    grips = (spec['grips'] if spec['two'] else [spec['grip']]) + list(spec.get('_extra_uv', []))
    pts = [(u * img.width, v * img.height) for u, v in grips]
    rimg = premul_rotate(img, spec['ang'])
    pts = [rot_point(p, img.size, rimg.size, spec['ang']) for p in pts]
    return rimg, pts


def find_eyes(ctx):
    body, core, thick = ctx['body'], ctx['core'], ctx['thick']
    inner = ndi.binary_erosion(core, iterations=max(2, int(thick * 1.2)))
    lum = body[..., :3].mean(-1)
    dark = (lum < 70) & (body[..., 3] > 200) & inner
    lab, n = ndi.label(dark)
    area_core = core.sum()
    eyes = []
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        m = lab[sl] == i
        a = m.sum()
        h, w = m.shape
        if 0.0003 * area_core < a < 0.012 * area_core and a / (h * w) > 0.5 and max(h, w) / max(1, min(h, w)) < 2.0:
            eyes.append((sl[0].stop, (sl[1].start + sl[1].stop) / 2))
    return max(e[0] for e in eyes) if eyes else ctx['top'] + 0.55 * ctx['core_h']


def eyes_of(ctx):
    """the character's dot eyes in body coords: list of (cx, cy, w, h)"""
    body, core, thick = ctx['body'], ctx['core'], ctx['thick']
    inner = ndi.binary_erosion(core, iterations=max(2, int(thick * 1.2)))
    lum = body[..., :3].mean(-1)
    dark = (lum < 70) & (body[..., 3] > 200) & inner
    lab, n = ndi.label(dark)
    area_core = core.sum()
    out = []
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        m = lab[sl] == i
        a = m.sum()
        h, w = m.shape
        if 0.0003 * area_core < a < 0.012 * area_core and a / (h * w) > 0.5 and max(h, w) / max(1, min(h, w)) < 2.0:
            ys, xs = np.where(m)
            out.append((sl[1].start + xs.mean(), sl[0].start + ys.mean(), w, h))
    return out


def scope_back(wname):
    """the back end of the scope (the eyepiece) as (u, v) of the weapon image"""
    im = np.asarray(Image.open(f'{WD}/{wname}.png').convert('RGBA'))
    al = im[..., 3] > 128
    Hh, Ww = al.shape
    cols = np.where(al[:int(0.27 * Hh)].any(0))[0]
    x0 = cols.min()
    ys = np.where(al[:int(0.30 * Hh), x0:x0 + max(3, int(0.02 * Ww))].any(1))[0]
    return ((x0 + 1.5) / Ww, (ys.min() + ys.max()) / 2 / Hh)


def reach_place(ctx, wimg, pts, spec):
    """weapon top-left (body coords) so the LEFT hand reaches grip 0 (trigger) and the RIGHT hand grip 1 (front),
    both within the real arm length, and the gun stays below the eyes wherever it is in front of the face.
    Prefers: front hand forward, grips near the wanted height, stock not sticking out, elbows a little bent."""
    SL = np.array(ctx['shoulders'][0], float)
    SR = np.array(ctx['shoulders'][1], float)
    L = ctx['L1'] + ctx['L2']
    r = REACH * L
    gt, gs = np.array(pts[0], float), np.array(pts[1], float)
    sil = ctx['body'][..., 3] > 128
    alpha = np.asarray(wimg)[..., 3] > 40
    Hw, Ww = alpha.shape
    col_top = np.where(alpha.any(0), alpha.argmax(0), 10 ** 6)      # each gun column's top row
    wleft = np.where(alpha.any(0))[0][0]
    eyes = eyes_of(ctx)
    pad = 0.06 * ctx['core_h']
    fx0 = min(e[0] - e[2] / 2 for e in eyes) - pad                # the face: from the left eye to the right eye
    fx1 = max(e[0] + e[2] / 2 for e in eyes) + pad
    eye_floor = find_eyes(ctx) + spec.get('eye_margin', EYE_MARGIN) * ctx['core_h']
    bend_w = spec.get('bend_w', BEND_W)
    y_pref = ctx['top'] + spec.get('y', 0.78) * ctx['core_h']
    best = None
    for px in np.arange(SL[0] - r, SL[0] + r + 1, 1.0):
        for py in np.arange(SL[1] - r, SL[1] + r + 1, 1.0):
            P = np.array([px, py])
            dl = np.hypot(*(P - SL))
            if dl > r:
                continue
            Q = P + (gs - gt)
            dr = np.hypot(*(Q - SR))
            if dr > r:
                continue
            wx, wy = px - gt[0], py - gt[1]
            c0, c1 = int(np.floor(fx0 - wx)), int(np.ceil(fx1 - wx))
            c0, c1 = max(c0, 0), min(c1, Ww)
            if c1 > c0 and wy + col_top[c0:c1].min() < eye_floor:
                continue
            score = Q[0] - 0.6 * abs((P[1] + Q[1]) / 2 - y_pref)
            row = int(np.clip(round(P[1]), 0, sil.shape[0] - 1))
            xr = np.where(sil[row])[0]
            if len(xr):
                score -= 0.4 * max(0.0, xr.min() - (wx + wleft))
            score -= bend_w * (max(0.0, dl - BEND_FROM * L) + max(0.0, dr - BEND_FROM * L))
            if best is None or score > best[0]:
                best = (score, wx, wy)
    return best


def stock_hold(ctx, wimg, wx, wy, x_from, x_to, S):
    """a point on the underside of the stock (weapon x between x_from and x_to) that the arm from S reaches:
    the reachable one closest to x_to"""
    r = REACH * (ctx['L1'] + ctx['L2'])
    alpha = np.asarray(wimg)[..., 3] > 128
    best = None
    for x in range(int(x_from), int(x_to)):
        col = np.where(alpha[:, x])[0]
        if not len(col):
            continue
        C = np.array([wx + x, wy + col.max() - 0.45 * ctx['hand_r']])
        if np.hypot(*(C - S)) <= r:
            best = C
    return best


def ik(S, T, L1, L2, side):
    S, T = np.asarray(S, float), np.asarray(T, float)
    v = T - S
    d = float(np.hypot(*v))
    if d >= L1 + L2 - 1e-3:
        return [tuple(S), tuple(S + v * L1 / (L1 + L2)), tuple(T)]
    d = max(d, abs(L1 - L2) + 1.0)
    u = v / max(1e-6, np.hypot(*v))
    a = np.arccos(np.clip((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d), -1, 1))
    cands = []
    for sgn in (1, -1):
        c, s_ = np.cos(sgn * a), np.sin(sgn * a)
        r = np.array([u[0] * c - u[1] * s_, u[0] * s_ + u[1] * c])
        cands.append(S + L1 * r)
    E = max(cands, key=lambda e: (side * e[0], e[1]))
    return [tuple(S), tuple(E), tuple(T)]


def close_eye(ctx, which='left'):
    """paint one dot eye shut (a short dark line), for aiming poses; changes only this render's body image"""
    import cv2
    from PIL import ImageDraw
    eyes = eyes_of(ctx)
    if len(eyes) < 2:
        return
    ex, ey, ew, eh = (min if which == 'left' else max)(eyes, key=lambda e: e[0])
    body = ctx['body'].copy()
    rgb = body[..., :3].astype(float).copy()
    lum = body[..., :3].mean(-1)
    H0, W0 = lum.shape
    yy, xx = np.mgrid[0:H0, 0:W0]
    rr = np.hypot((xx - ex) / (ew / 2), (yy - ey) / (eh / 2))
    m = rr < 2.05                                    # the dot, its anti-aliased and slightly pale rim, a feather zone
    ring = (rr >= 1.9) & (rr < 3.2) & (body[..., 3] > 250) & (lum > 90)
    A_ = np.stack([np.ones(ring.sum()), xx[ring], yy[ring]], 1)
    Af = np.stack([np.ones(m.sum()), xx[m], yy[m]], 1)
    for c in range(3):
        coef, *_ = np.linalg.lstsq(A_, rgb[..., c][ring], rcond=None)
        rgb[..., c][m] = Af @ coef                     # a smooth fit of the clean flesh around the dot
    soft = np.clip((2.05 - rr) / 0.3, 0, 1)[..., None]   # full fill inside 1.75, fading out to 2.05
    rgb = rgb * soft + body[..., :3] * (1 - soft)
    m = rr < 1.0
    eye_col = np.median(ctx['body'][..., :3][(lum < 70) & ndi.binary_dilation(m, iterations=1)], 0)
    SSf = 4
    H_, W_ = lum.shape
    lay = Image.new('RGBA', (W_ * SSf, H_ * SSf), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    half = ew * 0.68
    pts_ = [((ex + t * half) * SSf, (ey + 1.5 + 2.2 * (1 - t * t)) * SSf) for t in np.linspace(-1, 1, 15)]
    wline = max(2.0, ew * 0.34) * SSf
    col = tuple(int(c) for c in eye_col) + (255,)
    d.line(pts_, fill=col, width=int(wline), joint='curve')
    for px_, py_ in (pts_[0], pts_[-1]):
        d.ellipse([px_ - wline / 2, py_ - wline / 2, px_ + wline / 2, py_ + wline / 2], fill=col)
    lay = np.asarray(lay.resize((W_, H_), Image.LANCZOS)).astype(float)
    a = lay[..., 3:] / 255.0
    out_rgb = lay[..., :3] * a + rgb * (1 - a)
    body[..., :3] = out_rgb
    ctx['body'] = body
    ctx['body_img'] = RF.to_img(body)


def hold(fruit, wname, out_name=None):
    spec = WEAPONS[wname]
    # two-handed guns need the longer arms to really reach both grips; one-handed guns keep the walking arms
    ctx = RA.setup(fruit, RF.FRUITS[fruit], arm_scale=ARMED_ARM_SCALE if spec.get('two') else 1.0)
    if spec.get('squint'):
        close_eye(ctx, 'left')
    core = ctx['core']
    ys, xs = np.where(core)
    cw = xs.max() - xs.min() + 1
    ccx = (xs.max() + xs.min()) / 2
    b = RA.base(ctx, 0, pad_x=int(ctx['bw'] * 0.9), pad_top=int(ctx['bh'] * 0.9))
    W, Hc = b['size']
    to_canvas = lambda p: np.array(b['fwd'](*p)) + np.array([b['bx'], b['by']])
    w_px = spec['w'] * cw
    if spec.get('scope_eye'):
        spec = dict(spec, _extra_uv=[scope_back(wname)])
        WEAPONS['_tmp'] = spec
    if spec.get('two') and spec.get('across'):
        sil = ctx['body'][..., 3] > 128                     # the real outline, bumps included

        def edge(y, side):
            r_ = int(np.clip(round(y), 0, sil.shape[0] - 1))
            xr = np.where(sil[r_])[0]
            return xr.min() if side < 0 else xr.max()
        out = ctx['hand_r'] * 0.9
        y_rear = ctx['top'] + spec.get('y', 0.74) * ctx['core_h']
        for _ in range(5):
            _img, _pts = prepare(wname, w_px, spec)
            dx, dy = _pts[1][0] - _pts[0][0], _pts[1][1] - _pts[0][1]
            span = (edge(y_rear + dy, 1) + out) - (edge(y_rear, -1) - out)
            w_px = float(np.clip(w_px * span / dx, 1.1 * cw, 2.4 * cw))
    wimg, pts = prepare(wname, w_px, spec)
    if MATCH_OUTLINE:
        top, ch = ctx['top'], ctx['core_h']
        t_char = ring_thickness(ctx['body'].astype(float), range(int(top + 0.3 * ch), int(top + 0.8 * ch))) or 7.0
        native = np.asarray(Image.open(f'{WD}/{wname}.png').convert('RGBA')).astype(float)
        t_native = ring_thickness(native, range(int(native.shape[0] * 0.05), int(native.shape[0] * 0.95))) or 8.0
        t_now = t_native * w_px / native.shape[1]
        wimg, pts = add_stroke(wimg, OUTLINE_SHARE * t_char - t_now, pts)
    L1, L2, thick = ctx['L1'], ctx['L2'], ctx['thick']
    arms_back, arms_front, arms_top, hands_top = [], [], [], []
    weapon_behind = False
    stock_back = None
    sil_b = ctx['body'][..., 3] > 128

    def inside(pb):
        x_, y_ = int(round(pb[0])), int(round(pb[1]))
        return 0 <= y_ < sil_b.shape[0] and 0 <= x_ < sil_b.shape[1] and sil_b[y_, x_]

    def real_arm(k, pb):
        # an arm that really reaches: its length never exceeds the arm, a soft bend, elbow outward;
        # drawn in front of the body when the hand is in front of the body, behind it when the hand is outside
        S_ = b['shoulders'][k]
        T_ = to_canvas(pb)
        d_ = float(np.hypot(*(np.asarray(T_) - S_)))
        l_ = min(L1 + L2, d_ * 1.12)
        arm_ = ik(S_, T_, l_ * 0.52, l_ * 0.48, -1 if k == 0 else 1)
        if k == 0 and not spec.get('near_under'):
            arms_top.append(arm_)
        elif k == 0:
            arms_front.append(arm_)
        else:
            (arms_front if inside(pb) else arms_back).append(arm_)
        hands_top.append([tuple(T_)] * 3)
        return d_

    reach_report = []
    if spec.get('reach_hold'):
        best = reach_place(ctx, wimg, pts, spec)
        if best is None:
            raise RuntimeError(f'{fruit} {wname}: no position where both arms reach')
        _, wx, wy = best
        for k in (0, 1):
            reach_report.append(real_arm(k, (wx + pts[k][0], wy + pts[k][1])))
        wpos = to_canvas((wx, wy))
    elif spec.get('scope_reach'):
        # aiming through the scope: the scope's back end on the right eye; the near (right) hand on the trigger grip,
        # the far (left) hand under the stock where it can reach; the whole rifle in front, its stock on the cheek
        er = max(eyes_of(ctx), key=lambda e: e[0])
        wx = er[0] - er[2] * 0.5 - 1.0 - pts[2][0]
        wy = er[1] - pts[2][1]
        trig = (wx + pts[0][0], wy + pts[0][1])
        sup = stock_hold(ctx, wimg, wx, wy, 0, pts[2][0], np.array(ctx['shoulders'][0], float))
        if sup is None:
            raise RuntimeError('the far hand cannot reach the stock')
        reach_report.append(real_arm(0, sup))
        reach_report.append(real_arm(1, trig))
        wpos = to_canvas((wx, wy))
    elif spec.get('scope_eye'):
        # aiming through the scope: the rifle level at eye height, the scope's back end over the right eye,
        # the trigger hand on the grip, the right hand holding up the front
        er = max(eyes_of(ctx), key=lambda e: e[0])
        ex, ey = er[0] - er[2] * 0.5 - 1.0, er[1]
        wx, wy = ex - pts[2][0], ey - pts[2][1]
        grips_body = [(wx + p[0], wy + p[1]) for p in pts[:2]]
        T0, T1 = to_canvas(grips_body[0]), to_canvas(grips_body[1])
        S_ = b['shoulders'][1]
        l_eff = min(L1 + L2, float(np.hypot(*(np.asarray(T1) - S_))) * 1.15)
        arms_back.append(ik(S_, T1, l_eff * 0.52, l_eff * 0.48, 1))
        arms_back.append(RA.rest_arm(ctx, b, 0))      # placeholder, replaced below when the left hand holds the grip
        arms_back.pop()
        hands_top.append([tuple(T0)] * 3)
        hands_top.append([tuple(T1)] * 3)
        wpos = to_canvas((wx, wy))
        if spec.get('stock_behind'):
            # the stock goes behind the face toward the shoulder; the scope and everything from the grip on stay in front
            wa = np.asarray(wimg).copy()
            Hh, Ww = wa.shape[:2]
            xs_, ys_ = np.meshgrid(np.arange(Ww), np.arange(Hh))
            scope_bottom = pts[2][1] + 0.12 * Hh
            front = (xs_ >= pts[0][0]) | ((ys_ <= scope_bottom) & (xs_ >= pts[2][0] - 3))
            back = wa.copy(); back[front] = 0
            wa[~front] = 0
            stock_back = Image.fromarray(back, 'RGBA')
            wimg = Image.fromarray(wa, 'RGBA')
    elif spec['two'] and spec.get('aim'):
        # shooting stance: the gun on the side it fires to, stock pressed against the body (tucked behind its edge),
        # right hand on the grip behind the trigger, left hand under the pump / forend
        sil = ctx['body'][..., 3] > 128
        S_R = b['shoulders'][1]
        Ltot = L1 + L2
        y_hand = S_R[1] + spec.get('drop', 0.5) * Ltot              # canvas y of the trigger hand
        # body's right edge at that height, in canvas coords (body coords -> canvas is a near-identity here)
        yb = int(np.clip(round(y_hand - b['by']), 0, sil.shape[0] - 1))
        xr = np.where(sil[yb])[0]
        edge_c = (xr.max() if len(xr) else ctx['bw']) + b['bx']
        T_r = np.array([edge_c + spec.get('reach', 0.34) * Ltot, y_hand])   # far enough out that the arm shows
        wpos = T_r - np.array(pts[0])
        T_l = wpos + np.array(pts[1])
        d_ = float(np.hypot(*(T_r - S_R)))
        l_eff = min(Ltot, d_ * 1.22)
        arms_back.append(ik(S_R, T_r, l_eff * 0.52, l_eff * 0.48, 1))
        arms_back.append([tuple(b['shoulders'][0]), tuple((b['shoulders'][0] + T_l) / 2), tuple(T_l)])   # behind body and gun
        hands_top.append([tuple(T_r)] * 3)
        hands_top.append([tuple(T_l)] * 3)
        weapon_behind = True
    elif spec['two'] and spec.get('across'):
        # across the front: back hand at the body's left edge, front hand at its right edge
        wx = edge(y_rear, -1) - out - pts[0][0]
        wy = y_rear - pts[0][1]
        eye_bottom = find_eyes(ctx)
        alpha_w = np.asarray(wimg)[..., 3] > 40
        wtop = np.where(alpha_w.any(1))[0][0]
        if wy + wtop < eye_bottom + 0.04 * ctx['core_h']:
            wy = eye_bottom + 0.04 * ctx['core_h'] - wtop
        grips_body = [(wx + p[0], wy + p[1]) for p in pts]
        for k, side in ((0, -1), (1, 1)):
            T = to_canvas(grips_body[k])
            S_ = b['shoulders'][k]
            d_ = float(np.hypot(*(np.asarray(T) - S_)))
            l_eff = min(L1 + L2, d_ * 1.22)                 # gentle elbow bend, no chicken wings
            arms_back.append(ik(S_, T, l_eff * 0.52, l_eff * 0.48, side))
            hands_top.append([tuple(T)] * 3)
        wpos = to_canvas((wx, wy))
    elif spec['two']:
        mid = ((pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2)
        want = np.array([ccx + (0.0 if spec.get('centred') else 0.05 * cw), ctx['top'] + spec.get('y', 0.80) * ctx['core_h']])
        if spec.get('centred'):
            want[1] = ctx['top'] + 0.84 * ctx['core_h']
        wx, wy = want[0] - mid[0], want[1] - mid[1]            # weapon top-left in body coords
        eye_bottom = find_eyes(ctx)
        alpha = np.asarray(wimg)[..., 3] > 40
        wtop = np.where(alpha.any(1))[0][0]
        if wy + wtop < eye_bottom + 0.04 * ctx['core_h']:
            wy = eye_bottom + 0.04 * ctx['core_h'] - wtop
        if spec.get('clear_pit'):
            # keep the whole pit (the avocado's belly) visible: the gun goes just under it
            bd = ctx['body'].astype(float)
            rr, gg, bb_ = bd[..., 0], bd[..., 1], bd[..., 2]
            brown = (bd[..., 3] > 200) & (rr > gg + 25) & (gg > bb_ + 5) & (rr > 70) & (rr < 200) & core
            labp, npit = ndi.label(brown)
            if npit:
                big = labp == (np.argmax(ndi.sum(brown, labp, range(1, npit + 1))) + 1)
                pit_bottom = np.where(big.any(1))[0].max()
                wy = max(wy, pit_bottom + 2 - wtop)
        if spec.get('front_out'):
            # slide the weapon forward until the front hand is just past the body's right edge,
            # so the right arm goes around the body instead of across the face
            fgx, fgy = wx + pts[1][0], wy + pts[1][1]
            if spec.get('sil_out'):
                sil = ctx['body'][..., 3] > 128            # the real outline, bumps included
                hr = int(ctx['hand_r'])
                rows_ = [r for r in range(int(fgy) - hr, int(fgy) + hr + 1) if 0 <= r < sil.shape[0] and sil[r].any()]
                if rows_:
                    edge_r = max(np.where(sil[r])[0].max() for r in rows_)
                    need = edge_r + ctx['hand_r'] * 1.4 + spec.get('out_extra', 0.0) * (L1 + L2) - fgx
                    if need > 0:
                        wx += need
            else:
                r_ = int(np.clip(round(fgy), 0, core.shape[0] - 1))
                if core[r_].any():
                    need = np.where(core[r_])[0].max() + ctx['hand_r'] * 1.4 - fgx
                    if need > 0:
                        wx += need
        grips_body = [(wx + p[0], wy + p[1]) for p in pts]
        for k, side in ((0, -1), (1, 1)):
            T = to_canvas(grips_body[k])
            # both arms go behind the body: only the part outside the body shows, the hands grip the weapon on top
            if spec.get('gentle'):
                S_ = b['shoulders'][k]
                l_eff = min(L1 + L2, float(np.hypot(*(np.asarray(T) - S_))) * 1.15)   # soft bend, no raised elbow
                arms_back.append(ik(S_, T, l_eff * 0.52, l_eff * 0.48, side))
            else:
                arms_back.append(ik(b['shoulders'][k], T, L1, L2, side))
            hands_top.append([tuple(T)] * 3)
        wpos = to_canvas((wx, wy))
    else:
        T = b['shoulders'][1] + (L1 + L2) * np.array(spec['target'])
        arms_back.append(ik(b['shoulders'][1], T, L1, L2, 1))
        arms_back.append(RA.rest_arm(ctx, b, 0))
        hands_top.append([tuple(T)] * 3)
        wpos = T - np.array(pts[0])
    cv = b['canvas']
    draw = lambda arms: cv.alpha_composite(RA.draw_arms((W, Hc), arms, thick, ctx['c_in'], ctx['c_edge'], ctx['hand_r']))
    if arms_back:
        draw(arms_back)
    if stock_back is not None:
        RF.paste(cv, stock_back, float(wpos[0]), float(wpos[1]))
    if weapon_behind:
        RF.paste(cv, wimg, float(wpos[0]), float(wpos[1]))      # stock tucked behind the body's edge
    RA.put_body(b)
    if arms_front:
        draw(arms_front)
    if not weapon_behind:
        RF.paste(cv, wimg, float(wpos[0]), float(wpos[1]))
    if arms_top:
        draw(arms_top)
    draw(hands_top)
    a = np.asarray(cv)[..., 3] > 8
    ys, xs = np.where(a)
    out = cv.crop((xs.min() - 4, ys.min() - 4, xs.max() + 5, Hc))
    name_ = out_name or f'{fruit}_{wname}'
    out.save(f'{OUT}/{name_}.png')
    body_cx = b['tb_pos'][0] - (xs.min() - 4)
    import json
    json.dump(dict(body_cx=float(body_cx + b['tb'].width / 2)), open(f'{OUT}/{name_}.json', 'w'))
    hold.reach = (reach_report, ctx['L1'] + ctx['L2'])
    return out, Hc - ctx['margin'] - (ys.min() - 4)                # image, ground line inside the image


if __name__ == '__main__':
    pairs = [a.split(':') for a in sys.argv[1:]] or [('grape', 'squirt_gun')]
    for f, w in pairs:
        im, g = hold(f, w)
        print(f, w, im.size, 'ground', g)
