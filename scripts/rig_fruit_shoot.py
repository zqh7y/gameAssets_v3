"""Armed fruits that really fire their guns.

Per shot: the gun kicks back along its barrel and its muzzle jumps up (rotation about the hand or stock that holds
it), then springs back. Both hands stay on their grips, so the arms follow, always within their real length
(checked every frame). Heavy guns also rock the body back (the feet stay planted). The muzzle flash is drawn into
the frame; bullets, shells and smoke are separate sprites the game spawns, from the points saved for every frame.

Moving parts: the shotgun is pumped after each shot (the front hand rides the pump, a red shell flies out), the
sniper works its bolt with the trigger hand (a big brass case flies out), and the RPG's rocket leaves the tube and
is reloaded by hand.

Everything is drawn from the approved art: bodies, legs, arms, the guns and the Gemini effect sheets."""
import json
import os
import sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, '/home/claude/scripts')
import rig_fruit as RF
import rig_fruit_arms as RA
import rig_fruit_weapon as RW

WD = RW.WD
FX = WD + '/fx/parts/'
PARTS = WD + '/parts/'
OUT = '/home/claude/squished_assets/shoot'
FPS = 24
SSA = 3                       # supersampling for arms

# per gun: where shells come out (u, v of the gun art), which flash, how hard it kicks, what it shoots
GUNS = {
    'ak47': dict(eject=(0.46, 0.18), case='case_rifle', case_len=0.085, flash=['flash_rifle_1', 'flash_rifle_3'],
                 flash_len=0.42, kick=0.065, climb=6.0, push=3.5, lean=2.5, bullet='tracer', bullet_len=0.42,
                 bullet_speed=0.75, smoke='smoke_s', pivot='grip0'),
    'm4a1': dict(eject=(0.40, 0.33), case='case_rifle', case_len=0.075, flash=['flash_rifle_2', 'flash_rifle_0'],
                 flash_len=0.40, kick=0.055, climb=5.0, push=3.0, lean=2.0, bullet='tracer', bullet_len=0.40,
                 bullet_speed=0.78, smoke='smoke_s', pivot='grip0'),
    'shotgun': dict(eject=(0.49, 0.15), case='shell_shotgun', case_len=0.10, flash=['flash_shotgun_0'],
                    flash_len=0.62, kick=0.10, climb=11.0, push=8.0, lean=7.0, bullet='pellet', bullet_len=0.035,
                    bullet_speed=0.55, smoke='smoke_m', pivot='grip0'),
    'pistol': dict(eject=(0.53, 0.10), case='case_pistol', case_len=0.22, flash=['flash_pistol_0'],
                   flash_len=1.0, kick=0.18, climb=22.0, push=1.0, lean=1.0, bullet='tracer', bullet_len=0.9,
                   bullet_speed=1.6, smoke='smoke_s', pivot='grip0'),
    'uzi': dict(eject=(0.45, 0.17), case='case_pistol', case_len=0.12, flash=['flash_pistol_1', 'flash_pistol_0'],
                flash_len=0.66, kick=0.11, climb=9.0, push=1.0, lean=0.8, bullet='tracer', bullet_len=0.6,
                bullet_speed=1.1, smoke='smoke_s', pivot='grip0'),
    'sniper': dict(eject=(0.40, 0.40), case='case_sniper', case_len=0.11, flash=['flash_sniper'],
                   flash_len=0.66, kick=0.075, climb=11.0, push=7.0, lean=6.0, bullet='bullet_sniper_flying',
                   bullet_len=0.40, bullet_speed=1.0, smoke='smoke_m', pivot='support', bolt=(0.32, 0.44)),
    'rpg': dict(eject=None, case=None, flash=['flash_rifle_0'], flash_len=0.18, kick=0.03, climb=3.0, push=5.0,
                lean=3.5, bullet='rocket', bullet_len=0.62, bullet_speed=0.30, smoke='smoke_l', pivot='grip0'),
}
FRUIT_GUN = [('grape', 'm4a1'), ('cherry', 'ak47'), ('malina', 'shotgun'), ('malina_mini', 'pistol'),
             ('tomato', 'uzi'), ('potato', 'rpg'), ('avocado', 'sniper')]

_fx_cache = {}


def fx(name):
    if name not in _fx_cache:
        _fx_cache[name] = Image.open(FX + name + '.png').convert('RGBA')
    return _fx_cache[name]


# ---------------------------------------------------------------- gun layers

def prepare_img(img, scale_w, ang, uvs):
    """exactly what rig_fruit_weapon.prepare does, for any layer of the same gun art"""
    k = scale_w / img.width
    img = img.resize((max(1, int(round(img.width * k))), max(1, int(round(img.height * k)))), Image.LANCZOS)
    pts = [(u * img.width, v * img.height) for u, v in uvs]
    rimg = RW.premul_rotate(img, ang)
    pts = [RW.rot_point(p, img.size, rimg.size, ang) for p in pts]
    return rimg, pts


def muzzle_uv(img):
    a = np.asarray(img)[..., 3] > 128
    cols = np.where(a.any(0))[0]
    xr = cols.max()
    ys = np.where(a[:, max(0, xr - 3):xr + 1].any(1))[0]
    return (xr + 0.5) / a.shape[1], (ys.min() + ys.max()) / 2 / a.shape[0]


def rear_uv(img):
    a = np.asarray(img)[..., 3] > 128
    cols = np.where(a.any(0))[0]
    xl = cols.min()
    ys = np.where(a[:, xl:xl + 4].any(1))[0]
    return (xl + 0.5) / a.shape[1], (ys.min() + ys.max()) / 2 / a.shape[0]


def setup(fruit, wname):
    spec = RW.WEAPONS[wname]
    G = GUNS[wname]
    ctx = RA.setup(fruit, RF.FRUITS[fruit], arm_scale=RW.ARMED_ARM_SCALE if spec.get('two') else 1.0)
    ys, xs = np.where(ctx['core'])
    cw = xs.max() - xs.min() + 1
    w_px = spec['w'] * cw
    native = Image.open(f'{WD}/{wname}.png').convert('RGBA')
    # outline thickening, as in hold()
    top, ch = ctx['top'], ctx['core_h']
    t_char = RW.ring_thickness(ctx['body'].astype(float), range(int(top + 0.3 * ch), int(top + 0.8 * ch))) or 7.0
    nat = np.asarray(native).astype(float)
    t_native = RW.ring_thickness(nat, range(int(nat.shape[0] * 0.05), int(nat.shape[0] * 0.95))) or 8.0
    stroke = RW.OUTLINE_SHARE * t_char - t_native * w_px / native.width
    grips = spec['grips'] if spec.get('two') else [spec['grip']]
    names = ['grip0', 'grip1'][:len(grips)]
    uvs = list(grips)
    extra = {'muzzle': muzzle_uv(native), 'rear': rear_uv(native)}
    if G.get('eject'):
        extra['eject'] = G['eject']
    if wname == 'sniper':
        extra['scope'] = RW.scope_back(wname)
        extra['bolt'] = G['bolt']
    if wname == 'rpg':
        info = json.load(open(PARTS + 'parts.json'))['rpg']
        extra['mouth'] = (info['mouth_u'], info['mouth_v'])
        war = np.asarray(Image.open(PARTS + 'rpg_warhead.png'))[..., 3] > 128
        wy_, wx_ = np.where(war)
        extra['war_mid'] = ((wx_.min() + wx_.max()) / 2 / war.shape[1], (wy_.min() + wy_.max()) / 2 / war.shape[0])
    for k, v in extra.items():
        names.append(k)
        uvs.append(v)
    srcs = {'full': native}
    if wname == 'shotgun':
        srcs['gun'] = Image.open(PARTS + 'shotgun_body.png').convert('RGBA')
        srcs['pump'] = Image.open(PARTS + 'shotgun_pump.png').convert('RGBA')
    elif wname == 'rpg':
        srcs['gun'] = Image.open(PARTS + 'rpg_empty.png').convert('RGBA')
        srcs['war'] = Image.open(PARTS + 'rpg_warhead.png').convert('RGBA')
    else:
        srcs['gun'] = native
    layers, pts = {}, None
    for k, img in srcs.items():
        rimg, p = prepare_img(img, w_px, spec['ang'], uvs)
        if RW.MATCH_OUTLINE:
            rimg, p = RW.add_stroke(rimg, stroke, p)
        layers[k] = rimg
        pts = p
    P = {n: np.array(p, float) for n, p in zip(names, pts)}
    full = layers.pop('full')
    L1, L2 = ctx['L1'], ctx['L2']
    hands, layer_of = {}, {}
    if spec.get('reach_hold'):
        best = RW.reach_place(ctx, full, [P['grip0'], P['grip1']], spec)
        _, wx, wy = best
        hands = {0: 'grip0', 1: 'grip1'}
        layer_of = {0: 'top' if not spec.get('near_under') else 'front'}
    elif spec.get('scope_reach'):
        er = max(RW.eyes_of(ctx), key=lambda e: e[0])
        wx = er[0] - er[2] * 0.5 - 1.0 - P['scope'][0]
        wy = er[1] - P['scope'][1]
        sup = RW.stock_hold(ctx, full, wx, wy, 0, P['scope'][0], np.array(ctx['shoulders'][0], float))
        P['support'] = np.array(sup, float) - np.array([wx, wy])
        hands = {0: 'support', 1: 'grip0'}
        layer_of = {0: 'top'}
    else:
        T = np.array(ctx['shoulders'][1], float) + (L1 + L2) * np.array(spec['target'])
        wx, wy = T - P['grip0']
        hands = {1: 'grip0'}
        layer_of = {1: 'back'}
    sil = ctx['body'][..., 3] > 128
    if 1 in hands and 1 not in layer_of:
        hb = np.array([wx, wy]) + P[hands[1]]
        x_, y_ = int(round(hb[0])), int(round(hb[1]))
        inside = 0 <= y_ < sil.shape[0] and 0 <= x_ < sil.shape[1] and sil[y_, x_]
        layer_of[1] = 'front' if inside else 'back'
    pivot = P[G['pivot']]
    a0 = np.deg2rad(spec['ang'])
    S = dict(fruit=fruit, wname=wname, spec=spec, G=G, ctx=ctx, layers=layers, P=P, wx=wx, wy=wy, w_px=w_px,
             hands=hands, layer_of=layer_of, pivot=pivot, pivot_body=np.array([wx, wy]) + pivot,
             axis=np.array([np.cos(a0), -np.sin(a0)]), pad_x=int(ctx['bw'] * 1.3), pad_top=int(ctx['bh'] * 0.9))
    return S


# ---------------------------------------------------------------- body pose with recoil

def base_pose(ctx, i, pad_x, pad_top, lean=0.0, push=0.0, squash=0.0):
    """rig_fruit_arms.base plus a recoil reaction: lean (deg, + = top goes back), push (px, - = back) and squash;
    the feet stay where they would be without it, so the legs lean with the body"""
    W, Hc = ctx['W'] + 2 * pad_x, ctx['Hc'] + pad_top
    ground = Hc - ctx['margin']
    cx = W / 2
    bw, vis, body_bottom = ctx['bw'], ctx['vis'], ctx['body_bottom']
    lift_h, bob = ctx['lift_h'], ctx['bob']
    t = i / RA.NF
    s = np.sin(2 * np.pi * t)
    lift = [max(0.0, s) * lift_h, max(0.0, -s) * lift_h]
    up = abs(s) * bob
    sq = 0.025 * (abs(s) - 0.5) * 2 + squash
    sy_b, sx_b = 1 + sq, 1 - sq * 0.8
    ang = -ctx['tilt'] * s + lean
    bx0 = cx - bw / 2 + ctx['shift'] * s
    bx = bx0 + push
    by = ground - vis - body_bottom - up
    pivot = (bw / 2, body_bottom)
    tb, (ox, oy), fwd = RF.transform_body(ctx['body_img'], ang, sx_b, sy_b, pivot)
    _, _, fwd0 = RF.transform_body(ctx['body_img'], -ctx['tilt'] * s, 1 - (sq - squash) * 0.8, 1 + sq - squash, pivot)
    canvas = Image.new('RGBA', (W, Hc), (0, 0, 0, 0))
    for k in range(2):
        hx, hy = fwd(*ctx['hips'][k])
        Hh = (hx + bx, hy + by)
        hx0, _ = fwd0(*ctx['hips'][k])
        fl = ctx['fitted'][k]
        h0, f0 = fl['hip'], fl['foot']
        frac = lift[k] / lift_h if lift_h else 0
        kick = (-1 if k == 0 else 1) * frac * vis * 0.18
        F = (hx0 + bx0 + (f0[0] - h0[0]) + kick, ground - lift[k])          # planted foot
        syl = (F[1] - Hh[1]) / (f0[1] - h0[1])
        kx = (F[0] - Hh[0] - (f0[0] - h0[0])) / (F[1] - Hh[1])
        aa, bb, cc = 1.0, -kx, h0[0] - Hh[0] + kx * Hh[1]
        dd, ee, ff = 0.0, 1.0 / syl, h0[1] - Hh[1] / syl
        lay = fl['img'].convert('RGBa').transform((W, Hc), Image.AFFINE, (aa, bb, cc, dd, ee, ff),
                                                  resample=Image.BICUBIC).convert('RGBA')
        canvas.alpha_composite(lay)
    th = np.deg2rad(ang)
    R = np.array([[np.cos(th), np.sin(th)], [-np.sin(th), np.cos(th)]])
    shoulders = [np.array(fwd(*ctx['shoulders'][k])) + np.array([bx, by]) for k in range(2)]
    return dict(canvas=canvas, tb=tb, tb_pos=(bx + ox, by + oy), fwd=fwd, bx=bx, by=by, R=R, s=s, ang=ang,
                shoulders=shoulders, size=(W, Hc), ground=ground)


# ---------------------------------------------------------------- drawing helpers

def place_layer(size, img, src_pt, dst_pt, ang_deg, scale=1.0):
    """img rotated by ang_deg (counter-clockwise on screen) and scaled about src_pt, which lands on dst_pt"""
    th = np.deg2rad(ang_deg)
    c, s = np.cos(th), np.sin(th)
    # canvas -> image: v = (1/scale) * [[c, -s], [s, c]] (x - dst) + src
    a, b = c / scale, -s / scale
    d, e = s / scale, c / scale
    cc = src_pt[0] - a * dst_pt[0] - b * dst_pt[1]
    f = src_pt[1] - d * dst_pt[0] - e * dst_pt[1]
    return img.convert('RGBa').transform(size, Image.AFFINE, (a, b, cc, d, e, f),
                                         resample=Image.BICUBIC).convert('RGBA')


def rot(v, ang_deg):
    th = np.deg2rad(ang_deg)
    c, s = np.cos(th), np.sin(th)
    return np.array([c * v[0] + s * v[1], -s * v[0] + c * v[1]])


def draw_arms(size, arms, ctx):
    """rig_fruit_arms.draw_arms, but only over the arms' own area (much faster on big canvases)"""
    if not arms:
        return None
    pts = np.array([p for a in arms for p in a], float)
    m = ctx['hand_r'] + ctx['thick'] + 4
    x0, y0 = np.floor(pts.min(0) - m).astype(int)
    x1, y1 = np.ceil(pts.max(0) + m).astype(int)
    w, h = x1 - x0, y1 - y0
    local = [[(x - x0, y - y0) for x, y in a] for a in arms]
    lay = RA.draw_arms((w, h), local, ctx['thick'], ctx['c_in'], ctx['c_edge'], ctx['hand_r'])
    out = Image.new('RGBA', size, (0, 0, 0, 0))
    out.paste(lay, (x0, y0))
    return out


# ---------------------------------------------------------------- one frame

def frame(S, st):
    """st: walk (frame of the walk cycle), gun_back (px along the barrel), gun_up (px), th (deg, muzzle up),
    push/lean/squash (body), pump (0..1), war (None = no rocket, else px out of the tube), war_hand (bool),
    hand_over {k: canvas point or gun point name}, flash (sprite, scale), back_blast (scale)"""
    ctx, G, P = S['ctx'], S['G'], S['P']
    b = base_pose(ctx, st.get('walk', 0), S['pad_x'], S['pad_top'], st.get('lean', 0.0), st.get('push', 0.0),
                  st.get('squash', 0.0))
    size = b['size']
    to_canvas = lambda p: np.array(b['fwd'](*p)) + np.array([b['bx'], b['by']])
    spec_ang = S['spec']['ang']
    extra_ang = st.get('th', 0.0) + 0.5 * (b['ang'] - st.get('lean', 0.0)) + st.get('lean', 0.0) * 0.6
    axis_now = rot(S['axis'], extra_ang)
    T = to_canvas(S['pivot_body']) - axis_now * st.get('gun_back', 0.0) + np.array([0.0, -st.get('gun_up', 0.0)])

    def gp(p):                                          # gun-image point -> canvas
        return T + rot(np.asarray(p, float) - S['pivot'], extra_ang)

    pump_off = -S['axis'] * st.get('pump', 0.0) * GUNS['shotgun'].get('pump_len', 0.11) * S['w_px']
    war = st.get('war', 0.0)                        # the rocket sits in the tube unless a frame says it is gone (None)
    war_off = S['axis'] * (war if war is not None else 0.0) + np.asarray(st.get('war_lift', 0.0))
    part_off = {'pump': pump_off, 'war': war_off}
    point_layer = {'grip1': 'pump'} if S['wname'] == 'shotgun' else {}

    def point(name):
        p = P[name] + part_off.get(point_layer.get(name, ''), 0.0)
        return gp(p)

    # arms
    arms = {'back': [], 'front': [], 'top': []}
    hands_pts = []
    over = st.get('hand_over', {})
    reach = {}
    for k in (0, 1):
        S_ = b['shoulders'][k]
        if k in over:
            T_ = np.asarray(over[k], float) if not isinstance(over[k], str) else point(over[k])
        elif k in S['hands']:
            T_ = point(S['hands'][k])
        else:
            arms['back'].append(RA.rest_arm(ctx, b, k, b['s'] if k == 0 else -b['s']))   # the free arm swings
            continue
        d_ = float(np.hypot(*(T_ - S_)))
        L = ctx['L1'] + ctx['L2']
        reach[k] = d_ / L
        l_ = min(L, d_ * 1.12)
        arm = RW.ik(S_, T_, l_ * 0.52, l_ * 0.48, -1 if k == 0 else 1)
        arms[S['layer_of'][k]].append(arm)
        hands_pts.append([tuple(T_)] * 3)
    cv = b['canvas']
    for key in ('back',):
        lay = draw_arms(size, arms[key], ctx)
        if lay:
            cv.alpha_composite(lay)
    RA.put_body(b)
    lay = draw_arms(size, arms['front'], ctx)
    if lay:
        cv.alpha_composite(lay)
    # gun layers
    cv.alpha_composite(place_layer(size, S['layers']['gun'], S['pivot'], T, extra_ang))
    if 'pump' in S['layers']:
        cv.alpha_composite(place_layer(size, S['layers']['pump'], S['pivot'] - pump_off, T, extra_ang))
    if 'war' in S['layers'] and war is not None:
        cv.alpha_composite(place_layer(size, S['layers']['war'], S['pivot'] - war_off, T, extra_ang))
    lay = draw_arms(size, arms['top'], ctx)
    if lay:
        cv.alpha_composite(lay)
    lay = draw_arms(size, hands_pts, ctx)
    if lay:
        cv.alpha_composite(lay)
    # muzzle flash and back-blast
    barrel_ang = spec_ang + extra_ang
    meta = dict(muzzle=point('muzzle' if S['wname'] != 'rpg' else 'mouth'), ang=barrel_ang, reach=reach)
    if G.get('eject'):
        meta['eject'] = point('eject')
    if st.get('flash'):
        name, sc = st['flash']
        img = fx(name)
        L_ = G['flash_len'] * S['w_px'] * sc
        k_ = L_ / img.width
        cv.alpha_composite(place_layer(size, img, (0, img.height / 2), meta['muzzle'], barrel_ang, k_))
    if st.get('back_blast'):
        img = fx('backblast')
        L_ = 0.42 * S['w_px'] * st['back_blast']
        k_ = L_ / img.width
        cv.alpha_composite(place_layer(size, img, (img.width * 0.97, img.height * 0.55), point('rear'), barrel_ang, k_))
    meta['body_c'] = to_canvas((ctx['bw'] / 2, ctx['body_bottom'] * 0.5))
    meta['ground'] = b['ground']
    return cv, meta


# ---------------------------------------------------------------- firing cycles

def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def fit_reach(S, k, base, direction, max_len, limit=0.9):
    """how far (up to max_len) a hand can go from gun point base along direction and stay within limit of the arm"""
    sh = np.array(S['ctx']['shoulders'][k], float)
    L = S['ctx']['L1'] + S['ctx']['L2']
    org = np.array([S['wx'], S['wy']])
    best = 0.0
    for t in np.linspace(0, max_len, 60):
        if np.hypot(*(org + base + direction * t - sh)) <= limit * L:
            best = t
        else:
            break
    return best


def kick_states(G, w_px, profile, flash_names, extra=None):
    """a shot: per-frame kick amounts (1 = full kick on the firing frame)"""
    out = []
    for j, k in enumerate(profile):
        st = dict(gun_back=k * G['kick'] * w_px, th=k * G['climb'], push=-k * G['push'], lean=k * G['lean'],
                  squash=-0.012 * k * (G['push'] / 6.0))
        if j == 0 and flash_names:
            st['flash'] = (flash_names, 1.0)
        elif j == 1 and flash_names and len(profile) <= 3:      # fast guns: a smaller flash lingers one frame
            st['flash'] = (flash_names, 0.5)
        out.append(st)
    return out


def cycle(S):
    """the shoot strip (starts on the firing frame, loops back to rest) and the events the game must spawn"""
    G, w = S['G'], S['w_px']
    wn = S['wname']
    states, events = [], []
    if wn in ('ak47', 'm4a1'):
        for shot, fl in enumerate(G['flash']):          # two shots per loop, two flash shapes
            prof = [1.0, 0.42, 0.12] if shot == 0 else [0.9, 0.40, 0.10]
            events.append(dict(frame=len(states), shot=True))
            states += kick_states(G, w, prof, fl)
    elif wn == 'uzi':
        for shot, fl in enumerate(G['flash']):
            prof = [1.0, 0.30] if shot == 0 else [0.85, 0.25]
            events.append(dict(frame=len(states), shot=True))
            states += kick_states(G, w, prof, fl)
    elif wn == 'pistol':
        events.append(dict(frame=0, shot=True))
        states += kick_states(G, w, [1.0, 0.82, 0.56, 0.32, 0.15, 0.05, 0.0], G['flash'][0])
    elif wn == 'shotgun':
        events.append(dict(frame=0, shot=True))
        states += kick_states(G, w, [1.0, 0.86, 0.62, 0.38, 0.2, 0.08, 0.0], G['flash'][0])
        pump = [0.0, 0.35, 0.8, 1.0, 1.0, 0.75, 0.3, 0.05, 0.0, 0.0]
        for j, p in enumerate(pump):
            st = dict(pump=p)
            if j == 3:
                events.append(dict(frame=len(states), eject=True))
            states.append(st)
    elif wn == 'sniper':
        events.append(dict(frame=0, shot=True, no_eject=True))
        states += kick_states(G, w, [1.0, 0.9, 0.7, 0.48, 0.28, 0.13, 0.04, 0.0], G['flash'][0])
        # bolt: hand from the grip up to the bolt, lift, pull back, push, down, back to the grip
        grip, bolt = S['P']['grip0'], S['P']['bolt']
        lift = np.array([0.0, -0.035]) * w
        back = -S['axis'] * 0.10 * w
        keys = [(0.0, grip), (1.0, bolt), (1.0, bolt + lift), (1.0, bolt + lift + back), (1.0, bolt + lift + back),
                (1.0, bolt + lift), (1.0, bolt), (0.0, grip)]
        path = []
        for (_, p0), (_, p1) in zip(keys[:-1], keys[1:]):
            for t in (0.5, 1.0):
                path.append(p0 + (p1 - p0) * ease(t))
        for j, p in enumerate(path):
            if j == 7:
                events.append(dict(frame=len(states), eject=True))
            states.append(dict(hand_over={1: ('gunpt', p)}))
        states.append({})
    elif wn == 'rpg':
        events.append(dict(frame=0, shot=True, rocket=True))
        prof = [1.0, 0.65, 0.35, 0.15, 0.05, 0.0]
        for j, k in enumerate(prof):
            st = dict(gun_back=k * G['kick'] * w, th=k * G['climb'], push=-k * G['push'], lean=k * G['lean'],
                      war=None)
            if j == 0:
                st['flash'] = (G['flash'][0], 1.0)
            if j < 3:
                st['back_blast'] = [1.0, 0.8, 0.45][j]
            states.append(st)
        for _ in range(4):
            states.append(dict(war=None))
        # reload by hand: the front hand takes a new rocket from below the tube, lifts it to the mouth and pushes
        # it in; every hand position stays within the real arm (at most 90% of its length)
        grip = S['P']['grip1']
        grab = S['P']['mouth'] + S['axis'] * 0.05 * w                # the hand holds the rocket by its tail
        out = fit_reach(S, 1, grab, S['axis'], 0.16 * w)               # how far out the rocket starts
        downv = np.array([-S['axis'][1], S['axis'][0]])                  # perpendicular, pointing down
        down = fit_reach(S, 1, grab + S['axis'] * out, downv, 0.10 * w)
        start = grab + S['axis'] * out + downv * down
        seq = []
        for t in (0.33, 0.66, 1.0):                                      # hand down to take a rocket
            seq.append(dict(war=None, hand=grip + (start - grip) * ease(t)))
        for t in (0.0, 0.5, 1.0):                                        # rocket in the hand, up to the mouth
            dn = downv * down * (1 - ease(t))
            seq.append(dict(war=out, lift=dn, hand=grab + S['axis'] * out + dn))
        for t in (0.25, 0.5, 0.75, 1.0):                                 # push it in
            o = out * (1 - ease(t))
            seq.append(dict(war=o, hand=grab + S['axis'] * o))
        for t in (0.5, 1.0):                                             # hand back to the grip
            seq.append(dict(war=0.0, hand=grab + (grip - grab) * ease(t)))
        for s_ in seq:
            st = dict(war=s_['war'], hand_over={1: ('gunpt', s_['hand'])})
            if 'lift' in s_:
                st['war_lift'] = s_['lift']
            states.append(st)
        states.append(dict(war=0.0))
    return states, events


def render_cycle(S, states):
    frames, metas = [], []
    for st in states:
        st = dict(st)
        if 'hand_over' in st:
            ho = {}
            for k, v in st['hand_over'].items():
                ho[k] = v
            st['hand_over'] = ho
        cv, meta = frame_resolved(S, st)
        frames.append(cv)
        metas.append(meta)
    return frames, metas


def frame_resolved(S, st):
    """frame() with hand targets given as points on the gun ('gunpt', p) turned into canvas points"""
    if 'hand_over' in st and any(isinstance(v, tuple) and v[0] == 'gunpt' for v in st['hand_over'].values()):
        ho = {}
        for k, v in st['hand_over'].items():
            if isinstance(v, tuple) and v[0] == 'gunpt':
                ho[k] = gun_to_canvas(S, st, v[1])
            else:
                ho[k] = v
        st = dict(st, hand_over=ho)
    return frame(S, st)


def gun_to_canvas(S, st, p):
    ctx = S['ctx']
    b = base_pose(ctx, st.get('walk', 0), S['pad_x'], S['pad_top'], st.get('lean', 0.0), st.get('push', 0.0),
                  st.get('squash', 0.0))
    to_canvas = lambda q: np.array(b['fwd'](*q)) + np.array([b['bx'], b['by']])
    extra_ang = st.get('th', 0.0) + 0.5 * (b['ang'] - st.get('lean', 0.0)) + st.get('lean', 0.0) * 0.6
    axis_now = rot(S['axis'], extra_ang)
    T = to_canvas(S['pivot_body']) - axis_now * st.get('gun_back', 0.0) + np.array([0.0, -st.get('gun_up', 0.0)])
    return T + rot(np.asarray(p, float) - S['pivot'], extra_ang)


if __name__ == '__main__':
    pairs = [a.split(':') for a in sys.argv[1:]] or FRUIT_GUN
    for f, w in pairs:
        S = setup(f, w)
        states, events = cycle(S)
        frames, metas = render_cycle(S, states)
        worst = max(max(m['reach'].values()) for m in metas)
        print(f, w, len(frames), 'frames, longest arm reach', f'{worst:.0%}')


# ---------------------------------------------------------------- export for the game

EXPORT = '/home/claude/squished_assets/anim_export/shoot'
SHELL = dict(v=(-2.2, -8.5), v_rand=(1.2, 1.5), gravity=1.6, spin=(25, 40), bounce=0.32)    # px and frames at 24 fps


def export(fruit, wname):
    S = setup(fruit, wname)
    G = S['G']
    states, events = cycle(S)
    shoot, shoot_m = render_cycle(S, states)
    walk, walk_m = render_cycle(S, [dict(walk=i) for i in range(RA.NF)])
    idle, idle_m = frame(S, {})
    allf = shoot + walk + [idle]
    al = np.zeros(idle.size[::-1], bool)
    for f in allf:
        al |= np.asarray(f)[..., 3] > 8
    ys, xs = np.where(al)
    cx = float(idle_m['body_c'][0])
    ground = float(idle_m['ground'])
    half = int(np.ceil(max(cx - xs.min(), xs.max() - cx))) + 4
    x0 = int(round(cx)) - half
    y0 = int(ys.min()) - 4
    y1 = int(round(ground)) + 30
    fw, fh = 2 * half, y1 - y0
    os.makedirs(EXPORT, exist_ok=True)

    def strip(frames, name):
        sheet = Image.new('RGBA', (fw * len(frames), fh), (0, 0, 0, 0))
        for i, f in enumerate(frames):
            sheet.alpha_composite(f.crop((x0, y0, x0 + fw, y0 + fh)), (i * fw, 0))
        sheet.save(f'{EXPORT}/{fruit}_{wname}_{name}.png', optimize=True)

    strip(shoot, 'shoot')
    strip(walk, 'walk')
    strip([idle], 'idle')

    def pt(p):
        return [round(float(p[0]) - x0, 1), round(float(p[1]) - y0, 1)]

    def per(metas):
        out = []
        for m in metas:
            d = dict(muzzle=pt(m['muzzle']), angle=round(float(m['ang']), 1))
            if 'eject' in m:
                d['eject'] = pt(m['eject'])
            out.append(d)
        return out

    spawns = []
    for ev in events:
        s_ = []
        if ev.get('shot'):
            s_ += ['rocket'] if ev.get('rocket') else (['pellets'] if wname == 'shotgun' else ['bullet'])
            s_ += ['smoke']
            if G.get('case') and not ev.get('no_eject') and wname != 'shotgun':
                s_.append('shell')
        if ev.get('eject'):
            s_.append('shell')
        spawns.append(dict(frame=ev['frame'], spawn=s_))
    k = S['w_px'] / 242.0
    info = dict(
        fruit=fruit, gun=wname, frame_size=[fw, fh], ground_y=fh - 30, body_center_x=half,
        strips=dict(idle=dict(file=f'{fruit}_{wname}_idle.png', frames=1),
                    walk=dict(file=f'{fruit}_{wname}_walk.png', frames=RA.NF, fps=10, loop=True),
                    shoot=dict(file=f'{fruit}_{wname}_shoot.png', frames=len(shoot), fps=FPS,
                               loop=wname in ('ak47', 'm4a1', 'uzi'))),
        events=spawns, idle=per([idle_m])[0], walk=per(walk_m), shoot=per(shoot_m),
        bullet=dict(file=f'fx/{wname}_bullet.png', speed_px_per_s=round(G['bullet_speed'] * S['w_px'] * FPS),
                    anchor='the tip of the sprite is at its right edge, middle'),
        smoke=dict(file=f'fx/{wname}_smoke.png', start_scale=0.33, end_scale=1.0, life_s=0.8,
                   drift_px_per_s=[round(1.4 * k * FPS), round(-1.2 * k * FPS)], start_alpha=0.8),
    )
    if G.get('case'):
        info['shell'] = dict(file=f'fx/{wname}_shell.png',
                             start_velocity_px_per_s=[round(SHELL['v'][0] * k * FPS), round(SHELL['v'][1] * k * FPS)],
                             random_px_per_s=[round(SHELL['v_rand'][0] * k * FPS), round(SHELL['v_rand'][1] * k * FPS)],
                             gravity_px_per_s2=round(SHELL['gravity'] * k * FPS * FPS),
                             spin_deg_per_s=[SHELL['spin'][0] * FPS, SHELL['spin'][1] * FPS],
                             bounce=SHELL['bounce'], lands_on='ground_y +- 12 px, then lies flat; fade after 1.5 s')
    if wname == 'shotgun':
        info['pellets'] = dict(file='fx/shotgun_pellet.png', count=6, spread_deg=7,
                               speed_px_per_s=round(G['bullet_speed'] * S['w_px'] * FPS))
    if wname == 'rpg':
        info['rocket'] = dict(file='fx/rpg_rocket.png', frames=4, fps=24, speed_px_per_s=round(G['bullet_speed'] * S['w_px'] * FPS),
                              anchor='tail of the rocket body at the tube mouth on launch', explosion='fx/explosion.png')
    json.dump(info, open(f'{EXPORT}/{fruit}_{wname}.json', 'w'), indent=1)
    worst = max(max(m['reach'].values()) for m in shoot_m + walk_m + [idle_m])
    return info, worst
