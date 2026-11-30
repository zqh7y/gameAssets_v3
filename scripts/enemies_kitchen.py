"""The kitchen with the enemies (the Nov 29 set: the clips still show the butterfly, dropped Nov 30): the cherry holds the counter while small ants, fast ants and the butterfly come at
it, and it pops every one of them apart (the mouse was dropped Nov 29: Artem removed it from the game). Real art and the real strips throughout. No other
fruits: Artem only uses the cherry for now.

Every unit is at its game size next to the cherry, with the ants at half size as in every clip; the butterfly is
0.9 tiles.
Two cameras on the same fight: the whole kitchen (kitchen_enemies.mp4) and a close-up that follows the enemies
coming at the cherry (kitchen_enemies_closeup.mp4), where the sprites are drawn at 0.75 of their art size.
python3 enemies_kitchen.py   writes both into battle_area/kitchen/, with poster pictures"""
import os
import sys
import numpy as np
from PIL import Image

sys.path.insert(0, '/home/claude/scripts')
import kitchen_anim as KA
import shoot_preview as SP
import rig_fruit_shoot as SH
import ant_death as AD
import stage_hud as HUD
import floor_up as FU
from collections import deque
from kitchen_showcase import open_video

A = '/home/claude/squished_assets/anim_export/'
K = '/home/claude/squished_assets/battle_area/kitchen/'
FXE = SH.EXPORT + '/fx/'
FPS = 24
TOTAL = 400
SC = 0.58                                   # scene px -> kitchen picture px (as in kitchen_battle)
BW, BH = KA.W, KA.H
SW, SHH = int(BW / SC), int(BH / SC)
GROUND = int(675 / SC)
DY = KA.lay['ground_y'] - 675
OUT_W = 960
CHERRY = 0.221                              # scene px are the cherry's art px
FRUIT_X = 330
FIRE_X = 1300                               # the cherry opens fire once an enemy's front is this close
CW, CH = 1280.0, 720.0                      # the close-up camera's view, in scene px (shown at 960 x 540)
KINDS = {
    'ant': dict(strip='ant_small_walk.png', fps=12, sc=0.5 * 0.260 / CHERRY, speed=10.0, hp=4, death='small',
                splash='ant_small'),
    'fast': dict(strip='ant_fast_walk.png', fps=18, sc=0.5 * 0.220 / CHERRY, speed=17.0, hp=3, death='fast',
                 splash='ant_fast'),
    'butterfly': dict(strip='butterfly_fly.png', fps=18, sc=0.181 / CHERRY, speed=16.0, hp=3, death='butterfly',
                      splash='butterfly', fly=True),      # dropped Nov 30 (its files are in squished_assets/unused/)
    # Nov 30: every enemy is an ant; the mixed ants Artem kept, at their main-screen size (on_screen / the cherry's 0.455)
    'fire_ant': dict(strip='ant_enemies/fire_ant_walk.png', fps=24, sc=0.3085 / 0.455, splash='fire_ant'),
    'wasp_ant': dict(strip='ant_enemies/wasp_ant_fly.png', fps=24, sc=0.3117 / 0.455, splash='wasp_ant', fly=True),
    'butterfly_ant': dict(strip='ant_enemies/butterfly_ant_fly.png', fps=18, sc=0.3509 / 0.455, splash='butterfly_ant',
                          fly=True),
}
# who comes, when, where its centre starts (None: just off the right edge), and its wave (0 = the first one shown)
# floor 2's waves come in after the floor-up screen (it starts about 10 frames after wave 10 is cleared, at ~183)
WAVE = [('ant', 0, 1450.0, 0), ('ant', 0, 1740.0, 0), ('fast', 34, None, 1), ('butterfly', 92, None, 2),
        ('fast', 238, None, 3), ('ant', 238, 2150.0, 3), ('fast', 290, None, 4)]
STAGE = ('Kitchen', 1, 8)                   # the stage line starts at floor 1, wave 8: it shows 1-10 turning into 2-1
POSTERS = (90, 170, 205, 300)
FLOOR_UP_DELAY = 10                         # the last dot fills and the flag starts to flap first
CLIP_BEFORE, CLIP_AFTER = 30, 26            # the floor-up clip: this much of the fight before and after the screen


def scaled(im, sc, flip=False):
    if flip:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    return im.resize((max(1, int(round(im.width * sc))), max(1, int(round(im.height * sc)))), Image.LANCZOS)


def whiten(img):
    a = np.asarray(img).astype(np.float32)
    a[..., :3] = a[..., :3] * 0.5 + 127.5
    return Image.fromarray(a.astype(np.uint8), 'RGBA')


def zigzag(u):
    return (2 / np.pi) * np.arcsin(np.sin(2 * np.pi * u))


_K = {}


def kind(name):
    """the kind's frames (facing left, at scene size) and their measures"""
    if name not in _K:
        k = dict(KINDS[name])
        k['frames'] = [scaled(f, k['sc'], flip=True) for f in SP.load_strip(AD.in_use_or_unused(A + k['strip']), 8)]
        al = [np.asarray(f)[..., 3] > 60 for f in k['frames']]
        k['w'], k['h'] = k['frames'][0].size
        k['feet'] = max(np.where(a.any(1))[0].max() for a in al)
        k['left'] = min(np.where(a.any(0))[0].min() for a in al)
        ys, xs = np.where(al[0])
        k['c'] = np.array([xs.mean(), ys.mean()])
        k['half_h'] = (ys.max() - ys.min()) / 2
        k['splash_cache'] = {}
        _K[name] = k
    return _K[name]


def splash_strip(name, v):
    cache = kind(name)['splash_cache']
    if v not in cache:
        cache[v] = SP.load_strip(AD.in_use_or_unused(A + f"death_splashes/{KINDS[name]['splash']}_splash_{v}_anim.png"), 14)
    return cache[v]


def draw_flat_splash(im, sp, f):
    simg = splash_strip(sp['kind'], sp['v'])[min(13, f - sp['t0'])]
    simg = simg.convert('RGBa').rotate(sp['ang'], resample=Image.BICUBIC, expand=True).convert('RGBA')
    simg = simg.resize((simg.width, max(1, int(simg.height * 0.5))), Image.LANCZOS)
    SP.put(im, simg, sp['x'], GROUND - 6, 0, sp['sc'])


def main():
    rng = np.random.default_rng(5)
    # ---------------------------------------------------------------- the cherry and its AK (as in shoot_preview)
    C = SH.setup('cherry', 'ak47')
    G, w = C['G'], C['w_px']
    states, events = SH.cycle(C)
    cyc_frames, cyc_meta = SH.render_cycle(C, states)
    idle_frame, idle_meta = SH.frame(C, {})
    allf = cyc_frames + [idle_frame]
    al = np.zeros(idle_frame.size[::-1], bool)
    for f_ in allf:
        al |= np.asarray(f_)[..., 3] > 8
    ys, xs = np.where(al)
    x0, y0, x1, y1 = xs.min() - 4, ys.min() - 4, xs.max() + 5, ys.max() + 5
    off = np.array([FRUIT_X - idle_meta['body_c'][0], GROUND - idle_meta['ground']])
    crops = [f_.crop((x0, y0, x1, y1)) for f_ in allf]
    n = len(cyc_frames)
    k = w / 242.0
    hit_strips = [SP.load_strip(FXE + f'hit_spark_{i}.png', 5) for i in range(4)]
    bullet_img = Image.open(FXE + 'ak47_bullet.png').convert('RGBA')
    shell_img = Image.open(FXE + 'ak47_shell.png').convert('RGBA')
    smoke_img = Image.open(FXE + 'ak47_smoke.png').convert('RGBA')
    bullets, shells, smokes, sparks, splashes = [], [], [], [], []
    foes = []
    for name, t0, x, wv in WAVE:
        kd = kind(name)
        foes.append(dict(kind=name, t0=t0, x=(x if x is not None else SW + kd['w'] / 2 + 10), x0=None, y=0.0,
                         hits=0, flash=0, kb=0.0, push=0.0, state='wait', wave=wv))
    waves_done = 0
    hud = HUD.LineHUD(*STAGE)
    floor_now, floor_up = STAGE[1], None    # floor_up: (start frame, new floor)
    buf_w, buf_c = deque(maxlen=CLIP_BEFORE), deque(maxlen=CLIP_BEFORE)
    fu_w = fu_c = None

    def front(e):
        kd = kind(e['kind'])
        return e['x'] - kd['w'] / 2 + kd['left']

    def top(e):
        kd = kind(e['kind'])
        return e['y'] - kd['h'] / 2 if kd.get('fly') else GROUND - kd['feet']

    def aim(e):
        kd = kind(e['kind'])
        return np.array([e['x'] - kd['w'] / 2 + kd['c'][0], top(e) + kd['c'][1]])

    def fly_y(t):
        return GROUND - 330 - 300 * max(0.0, 1 - t / 60) + 70 * zigzag(t / 28)

    firing, j, cam = False, 0, None
    oh = int(round(BH * OUT_W / BW)) // 2 * 2
    vid = open_video(K + 'kitchen_enemies.mp4', OUT_W, oh)
    close = open_video(K + 'kitchen_enemies_closeup.mp4', OUT_W, 540)
    log = []
    for f in range(TOTAL):
        # ------------------------------------------------------------ the enemies come
        for e in foes:
            kd = kind(e['kind'])
            if e['state'] == 'wait' and f >= e['t0']:
                e.update(state='alive', x0=e['x'])
            if e['state'] != 'alive':
                continue
            t = f - e['t0']
            e['push'] += e['kb']
            e['kb'] *= 0.5
            e['x'] = e['x0'] - kd['speed'] * t + e['push']
            if kd.get('fly'):                         # zig-zags down from high up, then along at mid-height
                e['y'] = fly_y(t)
                e['vy'] = fly_y(t + 1) - e['y']
        live = [e for e in foes if e['state'] == 'alive' and front(e) < SW]
        in_range = [e for e in live if front(e) < FIRE_X]
        target = min(in_range, key=front) if in_range else None
        # ------------------------------------------------------------ the cherry fires while anything is in range
        if not firing and target is not None:
            firing, j = True, 0
        cf = n
        if firing:
            cf = j % n
            mt = cyc_meta[cf]
            mz = np.array(mt['muzzle']) + off
            for ev in events:
                if ev['frame'] != cf:
                    continue
                if ev.get('shot'):
                    tgt = aim(target) if target is not None else mz + np.array([1000.0, 0.0])
                    base_ang = float(np.rad2deg(np.arctan2(-(tgt - mz)[1], (tgt - mz)[0])))
                    d = np.array([np.cos(np.deg2rad(base_ang)), -np.sin(np.deg2rad(base_ang))])
                    bullets.append(dict(p=mz.copy(), d=d, ang=base_ang, t=f, speed=G['bullet_speed'] * w))
                    smokes.append(dict(p=mz + np.array([10, -2]) * k, t=f + 1, s0=0.33, s1=1.0, life=20,
                                       v=np.array([1.4, -1.2]) * k))
                if (ev.get('shot') and not ev.get('no_eject') and G.get('case')) or ev.get('eject'):
                    ep = np.array(mt['eject']) + off
                    v = np.array([SH.SHELL['v'][0] + rng.uniform(-1, 1) * SH.SHELL['v_rand'][0],
                                  SH.SHELL['v'][1] + rng.uniform(-1, 1) * SH.SHELL['v_rand'][1]]) * k
                    shells.append(dict(p=ep.copy(), v=v, ang=rng.uniform(0, 360),
                                       spin=rng.choice([-1, 1]) * rng.uniform(*SH.SHELL['spin']),
                                       gy=GROUND + rng.uniform(-14, 10), bounced=0, rest=None))
            j += 1
            if j % n == 0 and target is None:
                firing = False
        # ------------------------------------------------------------ the close-up camera
        recent = [e for e in foes if e['state'] == 'dead' and f - e['dead'] < 16]
        focus = recent[-1] if recent else (min(live, key=front) if live else None)
        if focus is None:
            tgt_c = np.array([CW / 2, GROUND - 200.0])
        else:
            fx_ = focus['dead_front'] if focus['state'] == 'dead' else front(focus)
            ty = GROUND - 200.0
            if kind(focus['kind']).get('fly'):
                ty = min(ty, (focus['dead_y'] if focus['state'] == 'dead' else focus['y']) + 230)
            tgt_c = np.array([np.clip(fx_ - 420, CW / 2, 1500), ty])          # the enemy right of centre, the cherry in view
        cam = tgt_c if cam is None else cam + (tgt_c - cam) * 0.1
        cam = np.array([np.clip(cam[0], CW / 2, SW - CW / 2), np.clip(cam[1], CH / 2 + 14, SHH - CH / 2)])
        # ------------------------------------------------------------ draw: floor, smoke, shadows
        im = Image.new('RGBA', (SW, SHH), (0, 0, 0, 0))
        for sp in splashes:
            if f >= sp['t0']:
                draw_flat_splash(im, sp, f)
        for sm in smokes:
            age = f - sm['t']
            if 0 <= age < sm['life']:
                q = age / sm['life']
                sm['p'] = sm['p'] + sm['v'] * (1 - q * 0.5)
                sc = sm['s0'] + (sm['s1'] - sm['s0']) * (1 - (1 - q) ** 2)
                SP.put(im, smoke_img, sm['p'][0], sm['p'][1], 0, sc, alpha=0.8 * (1 - q) ** 1.3)
        SP.shadow(im, FRUIT_X, GROUND + 2, 150 * max(1.0, k ** 0.5), 26)
        for e in foes:
            if e['state'] != 'alive':
                continue
            kd = kind(e['kind'])
            cx = aim(e)[0]
            if kd.get('fly'):
                h = max(0.0, GROUND - (e['y'] + kd['h'] * 0.3))
                SP.shadow(im, cx, GROUND + 2, 130 * (1 - min(h, 900) / 1400), int(40 * (1 - min(h, 900) / 1200)))
            else:
                SP.shadow(im, cx, GROUND + 2, (kd['w'] - kd['left']) * 0.75, 20)
        # ------------------------------------------------------------ the enemies, then their pops
        order = sorted(foes, key=lambda e: 1 if kind(e['kind']).get('fly') else 0)
        for e in order:
            kd = kind(e['kind'])
            if e['state'] == 'alive':
                img = kd['frames'][int((f - e['t0']) * kd['fps'] / FPS) % 8]
                e['last'] = img
                if e['flash'] > 0:
                    img = whiten(img)
                    e['flash'] -= 1
                if kd.get('fly'):
                    ang = float(np.clip(0.5 * e.get('vy', 0.0), -10, 10))
                    SP.put(im, img, e['x'], e['y'], ang, 1.0)
                else:
                    im.alpha_composite(img, (int(round(e['x'] - kd['w'] / 2)), int(round(GROUND - kd['feet']))))
            elif e['state'] == 'dead':
                age = f - e['dead'] - 1
                if 0 <= age < AD.LENGTH['pieces']:
                    if kd.get('fly'):
                        ground = e['dead_y'] - kd['h'] / 2 + SP.bottom_row(e['last'])
                    else:
                        ground = GROUND
                    AD.draw(SP.put, im, e['death'], age, e['x'], ground, e['last'], kd['sc'], floor=GROUND)
        # ------------------------------------------------------------ the cherry
        im.alpha_composite(crops[cf], (int(round(x0 + off[0])), int(round(y0 + off[1]))))
        # ------------------------------------------------------------ shells, bullets, hits
        for s in shells:
            if s['rest'] is None:
                s['v'][1] += SH.SHELL['gravity'] * k
                s['p'] += s['v']
                s['ang'] += s['spin']
                if s['p'][1] >= s['gy'] and s['v'][1] > 0:
                    s['p'][1] = s['gy']
                    if s['bounced'] < 1:
                        s['v'] = np.array([s['v'][0] * 0.55, -s['v'][1] * SH.SHELL['bounce']])
                        s['spin'] *= 0.5
                        s['bounced'] += 1
                    else:
                        s['rest'] = f
                        s['ang'] = round(s['ang'] / 180) * 180 + rng.uniform(-12, 12)
            SP.put(im, shell_img, s['p'][0], s['p'][1], s['ang'], 1.0)
        for bl in bullets:
            if bl.get('done'):
                continue
            bl['p'] = bl['p'] + bl['d'] * (bl['speed'] if f > bl['t'] else bl['speed'] * 0.35)
            hit = None
            for e in sorted([e for e in foes if e['state'] == 'alive'], key=front):
                if bl['p'][0] >= front(e) and abs(bl['p'][1] - aim(e)[1]) < kind(e['kind'])['half_h'] + 30:
                    hit = e
                    break
            if hit is not None:
                e, kd = hit, kind(hit['kind'])
                bl['done'] = True
                sparks.append(dict(p=np.array([front(e) + 14.0, bl['p'][1]]), t=f, k=int(rng.integers(4)),
                                   ang=rng.uniform(-25, 25)))
                e['hits'] += 1
                e['flash'] = 1
                e['kb'] = 6.0 if kd.get('fly') else 9.0
                if e['hits'] >= kd['hp']:
                    e.update(state='dead', dead=f, dead_front=front(e), dead_y=e['y'],
                             death=AD.start('pieces', rng, kd['sc'], kind=kd['death']))
                    splashes.append(dict(kind=e['kind'], x=aim(e)[0] - (40 if kd.get('fly') else 0),
                                         t0=f + (8 if kd.get('fly') else 2), v=int(rng.integers(8)),
                                         ang=rng.uniform(0, 360), sc=kd['sc'] * rng.uniform(0.9, 1.02)))
                    log.append((e['kind'], f, int(front(e))))
                continue
            if bl['p'][0] > SW + 300 or bl['p'][1] < -300:
                bl['done'] = True
                continue
            SP.put(im, bullet_img, bl['p'][0], bl['p'][1], bl['ang'], 1.0, anchor=(1.0, 0.5))
        for sp in sparks:
            age = f - sp['t']
            if 0 <= age < 5:
                SP.put(im, hit_strips[sp['k']][age], sp['p'][0], sp['p'][1], sp['ang'], 1.0)
        # ------------------------------------------------------------ onto the living kitchen: both cameras
        room = KA.frame(f / FPS)
        bg = room.copy()
        fr = im.resize((BW, BH), Image.LANCZOS)
        if DY >= 0:
            bg.alpha_composite(fr.crop((0, 0, BW, BH - DY)), (0, DY))
        else:
            bg.alpha_composite(fr.crop((0, -DY, BW, BH)), (0, 0))
        out = bg.convert('RGB').resize((OUT_W, oh), Image.LANCZOS)
        # the stage banner: a wave is cleared when all of its enemies have popped
        while any(e['wave'] == waves_done for e in foes) and all(e['state'] == 'dead' for e in foes
                                                                  if e['wave'] == waves_done):
            waves_done += 1
        fl, wv = HUD.floor_wave(STAGE[1], STAGE[2], waves_done)
        hud.set(fl, wv, f)
        if fl > floor_now:                                  # a floor was cleared: the floor-up screen comes
            floor_now, floor_up = fl, (f + FLOOR_UP_DELAY, fl)
            fu_w = open_video(K + 'floor_up.mp4', OUT_W, oh)        # its own clip, with a bit of the fight before
            fu_c = open_video(K + 'floor_up_closeup.mp4', OUT_W, 540)
            for b_ in buf_w:
                fu_w.stdin.write(b_)
            for b_ in buf_c:
                fu_c.stdin.write(b_)
        hud.draw(out, f)
        if floor_up is not None:
            out = FU.apply(out, f - floor_up[0], floor_up[1])
        vid.stdin.write(np.asarray(out).tobytes())
        box = (cam[0] - CW / 2, cam[1] - CH / 2, cam[0] + CW / 2, cam[1] + CH / 2)
        pbox = (box[0] * SC, box[1] * SC + DY, box[2] * SC, box[3] * SC + DY)
        cu = room.resize((OUT_W, 540), Image.LANCZOS, box=pbox)
        cu.alpha_composite(im.resize((OUT_W, 540), Image.LANCZOS, box=box))
        cu = cu.convert('RGB')
        hud.draw(cu, f)
        if floor_up is not None:
            cu = FU.apply(cu, f - floor_up[0], floor_up[1])
        close.stdin.write(np.asarray(cu).tobytes())
        bw_, bc_ = np.asarray(out).tobytes(), np.asarray(cu).tobytes()
        buf_w.append(bw_)
        buf_c.append(bc_)
        if fu_w is not None:
            fu_w.stdin.write(bw_)
            fu_c.stdin.write(bc_)
            if f >= floor_up[0] + FU.LEN + CLIP_AFTER:
                for v in (fu_w, fu_c):
                    v.stdin.close()
                    v.wait()
                fu_w = fu_c = None
        if floor_up is not None and f == floor_up[0] + 22:
            out.save(K + 'floor_up.jpg', quality=85)
            cu.save(K + 'floor_up_closeup.jpg', quality=85)
        if f in POSTERS:
            out.save(f'/tmp/_poster_wide_{f}.jpg', quality=85)
            cu.save(f'/tmp/_poster_close_{f}.jpg', quality=85)
    for v in (vid, close):
        v.stdin.close()
        v.wait()
    print('deaths (kind, frame, front x):', log)
    print('still alive at the end:', [e['kind'] for e in foes if e['state'] != 'dead'])
    for v in (fu_w, fu_c):
        if v is not None:
            v.stdin.close()
            v.wait()
    print('floor up:', floor_up)
    for name in ('kitchen_enemies.mp4', 'kitchen_enemies_closeup.mp4', 'floor_up.mp4', 'floor_up_closeup.mp4'):
        print(name, round(os.path.getsize(K + name) / 1e6, 2), 'MB')


if __name__ == '__main__':
    main()
