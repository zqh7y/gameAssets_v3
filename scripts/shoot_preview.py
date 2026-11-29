"""Preview GIFs: an armed fruit fires at small ants walking in. Bullets fly from the muzzle, hit the ants (hit
sparks, a white flash, a little knock-back) and kill them (the ant flattens into its juice splash); shells fly out
and bounce on the floor; smoke puffs drift away; the RPG rocket trails smoke and explodes. Everything is the real
art and the real shoot strips.

usage: python3 shoot_preview.py fruit gun out.gif"""
import sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, '/home/claude/scripts')
import rig_fruit_shoot as SH
import ant_death as AD
from gif_tools import save_gif

A = '/home/claude/squished_assets/anim_export/'
FXE = SH.EXPORT + '/fx/'
ANT_SCALE = 0.5 * 0.260 / 0.221      # ants half the size they had next to the fruits (asked by Artem)
SCENE_W, SCENE_H, GROUND = 1500, 560, 470
OUT_SCALE = 0.5
SPLASH_FLAT = 1.0      # 0.5 for side-view stages: the splash lies flat on the ground

# when each gun fires in the 96-frame preview, and how many hits kill a small ant
PLAN = {
    'ak47': dict(bursts=[(12, 3), (50, 3)], kills=4),
    'm4a1': dict(bursts=[(12, 3), (50, 3)], kills=4),
    'uzi': dict(bursts=[(12, 4), (50, 4)], kills=6),
    'pistol': dict(bursts=[(12, 1), (21, 1), (30, 1), (52, 1), (61, 1), (70, 1)], kills=3),
    'shotgun': dict(bursts=[(16, 1), (56, 1)], kills=1),
    'sniper': dict(bursts=[(14, 1), (54, 1)], kills=1),
    'rpg': dict(bursts=[(10, 1), (52, 1)], kills=1),
}


def load_strip(path, n):
    im = Image.open(path).convert('RGBA')
    w = im.width // n
    return [im.crop((i * w, 0, (i + 1) * w, im.height)) for i in range(n)]


def bottom_row(img):
    a = np.asarray(img)[..., 3] > 40
    return np.where(a.any(1))[0].max()


def floor_bg():
    d = np.asarray(Image.open('/home/claude/squished_assets/bush_set/dirt_texture.png').convert('RGB')).astype(float)
    d = np.array([216.0, 184.0, 144.0]) + (d - d.reshape(-1, 3).mean(0)) * 0.9
    tile = Image.fromarray(np.clip(d, 0, 255).astype(np.uint8))
    bg = Image.new('RGB', (SCENE_W, SCENE_H))
    for y in range(0, SCENE_H, tile.height):
        for x in range(0, SCENE_W, tile.width):
            bg.paste(tile, (x, y))
    return bg.convert('RGBA')


def faded(img, alpha):
    if alpha >= 0.999:
        return img
    a = np.asarray(img).copy()
    a[..., 3] = (a[..., 3] * max(0.0, alpha)).astype(np.uint8)
    return Image.fromarray(a, 'RGBA')


def put(dst, img, cx, cy, ang=0.0, scale=1.0, alpha=1.0, anchor=(0.5, 0.5)):
    if alpha <= 0.01 or scale <= 0.01:
        return
    img = faded(img, alpha)
    src = (img.width * anchor[0], img.height * anchor[1])
    dst.alpha_composite(SH.place_layer(dst.size, img, src, (cx, cy), ang, scale))


def shadow(dst, cx, cy, w, h, a=60):
    lay = Image.new('RGBA', dst.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).ellipse([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], fill=(60, 40, 20, a))
    dst.alpha_composite(lay)


def main(fruit, gun, out_path, total=96, fruit_x=250, ants_at=(0, 30), ant_speed=9.0, seed=7, death='pieces',
         view=None, bursts=None, transparent=False, on_frame=None):
    rng = np.random.default_rng(seed)
    plan_cfg = dict(PLAN[gun], **({'bursts': bursts} if bursts else {}))
    S = SH.setup(fruit, gun)
    G, w = S['G'], S['w_px']
    states, events = SH.cycle(S)
    cyc_frames, cyc_meta = SH.render_cycle(S, states)
    idle_frame, idle_meta = SH.frame(S, {})
    allf = cyc_frames + [idle_frame]
    al = np.zeros(idle_frame.size[::-1], bool)
    for f in allf:
        al |= np.asarray(f)[..., 3] > 8
    ys, xs = np.where(al)
    x0, y0, x1, y1 = xs.min() - 4, ys.min() - 4, xs.max() + 5, ys.max() + 5
    off = np.array([fruit_x - idle_meta['body_c'][0], GROUND - idle_meta['ground']])
    crops = [f.crop((x0, y0, x1, y1)) for f in allf]
    n = len(cyc_frames)
    plan = [n] * total
    shot_frames = []
    for start, loops in plan_cfg['bursts']:
        for j in range(n * loops):
            if start + j < total:
                plan[start + j] = j % n
                for ev in events:
                    if ev['frame'] == j % n:
                        shot_frames.append((start + j, ev))
    ant_frames = [im.transpose(Image.FLIP_LEFT_RIGHT) for im in load_strip(A + 'ant_small_walk.png', 8)]
    ant_frames = [im.resize((int(im.width * ANT_SCALE), int(im.height * ANT_SCALE)), Image.LANCZOS) for im in ant_frames]
    ant_bottom = max(bottom_row(im) for im in ant_frames)
    splash = [load_strip(A + f'death_splashes/ant_small_splash_{k}_anim.png', 14) for k in (2, 5)]
    hit_strips = [load_strip(FXE + f'hit_spark_{k}.png', 5) for k in range(4)]
    expl = load_strip(FXE + 'explosion.png', 14)
    rocket = load_strip(FXE + 'rpg_rocket.png', 4)
    bullet_img = Image.open(FXE + (f'{gun}_bullet.png' if gun not in ('shotgun', 'rpg') else
                                   ('shotgun_pellet.png' if gun == 'shotgun' else 'rpg_flash.png'))).convert('RGBA')
    shell_img = Image.open(FXE + f'{gun}_shell.png').convert('RGBA') if G.get('case') else None
    smoke_img = Image.open(FXE + f'{gun}_smoke.png').convert('RGBA')
    trail_img = Image.open(FXE + 'ak47_smoke.png').convert('RGBA')
    ants = [dict(x=SCENE_W + 60 + 40 * (i % 2), t0=t0, hits=0, dead=None, kb=0.0, flash=0) for i, t0 in enumerate(ants_at)]
    bullets, shells, smokes, sparks, splashes, booms = [], [], [], [], [], []
    bg = floor_bg() if not transparent else Image.new('RGBA', (SCENE_W, SCENE_H), (0, 0, 0, 0))
    frames_out = []
    k = w / 242.0
    fade_end = lambda f: 1.0 if f < total - 14 else max(0.0, (total - 1 - f) / 13)

    def live_ants(f):
        return [a for a in ants if a['dead'] is None and f >= a['t0'] and a['x'] < SCENE_W + 40]

    def kill(a, f, at=None):
        a['dead'] = f
        if death != 'squash':
            a['death'] = AD.start(death, rng, ANT_SCALE)
        dx = 30 * ANT_SCALE if death == 'ko' else 0
        t0 = f + 1 + (0 if death == 'squash' else AD.SPLASH_AT[death])     # death frame 0 is the frame after the hit
        splashes.append(dict(x=(a['x'] if at is None else at[0]) + dx, y=GROUND - 40, t0=t0, v=len(splashes) % 2,
                             ang=rng.uniform(0, 360)))

    for f in range(total):
        im = bg.copy()
        for sp in splashes:                                   # floor layer
            if f >= sp['t0']:
                simg = splash[sp['v']][min(13, f - sp['t0'])]
                if SPLASH_FLAT != 1.0:                         # turn it, then squash it flat onto the ground
                    simg = simg.convert('RGBa').rotate(sp['ang'], resample=Image.BICUBIC, expand=True).convert('RGBA')
                    simg = simg.resize((simg.width, max(1, int(simg.height * SPLASH_FLAT))), Image.LANCZOS)
                    put(im, simg, sp['x'], GROUND - 6, 0, ANT_SCALE * 0.9, alpha=fade_end(f))
                else:
                    put(im, simg, sp['x'], sp['y'], sp['ang'], ANT_SCALE * 0.9, alpha=fade_end(f))
        for fr, ev in shot_frames:                            # spawn
            if fr != f:
                continue
            m = cyc_meta[plan[f]]
            mz = np.array(m['muzzle']) + off
            ang = m['ang']
            if ev.get('shot'):
                live = live_ants(f)
                if live:
                    a = min(live, key=lambda a_: a_['x'])
                    tgt = np.array([a['x'] - a.get('img_w', 300) * 0.18, GROUND - ant_bottom * 0.42])
                else:
                    tgt = mz + np.array([np.cos(np.deg2rad(ang)), -np.sin(np.deg2rad(ang))]) * 1000
                base_ang = float(np.rad2deg(np.arctan2(-(tgt - mz)[1], (tgt - mz)[0])))
                if gun == 'shotgun':
                    for _ in range(6):
                        a_ = base_ang + rng.uniform(-7, 7)
                        d = np.array([np.cos(np.deg2rad(a_)), -np.sin(np.deg2rad(a_))])
                        bullets.append(dict(p=mz.copy(), d=d, ang=a_, t=f, speed=G['bullet_speed'] * w * rng.uniform(0.9, 1.1),
                                            kind='pellet', trail=[]))
                else:
                    d = np.array([np.cos(np.deg2rad(base_ang)), -np.sin(np.deg2rad(base_ang))])
                    bullets.append(dict(p=mz.copy(), d=d, ang=base_ang, t=f, speed=G['bullet_speed'] * w,
                                        kind='rocket' if gun == 'rpg' else 'bullet', trail=[]))
                smokes.append(dict(p=mz + np.array([10, -2]) * k, t=f + 1, s0=0.33, s1=1.0, life=20,
                                   v=np.array([1.4, -1.2]) * k, img=smoke_img))
            if (ev.get('shot') and not ev.get('no_eject') and G.get('case') and gun != 'shotgun') or ev.get('eject'):
                ep = np.array(m['eject']) + off
                v = np.array([SH.SHELL['v'][0] + rng.uniform(-1, 1) * SH.SHELL['v_rand'][0],
                              SH.SHELL['v'][1] + rng.uniform(-1, 1) * SH.SHELL['v_rand'][1]]) * k
                shells.append(dict(p=ep.copy(), v=v, ang=rng.uniform(0, 360),
                                   spin=rng.choice([-1, 1]) * rng.uniform(*SH.SHELL['spin']),
                                   gy=GROUND + rng.uniform(-14, 10), bounced=0, rest=None))
        for sm in smokes:                                     # smoke, behind the fruit
            age = f - sm['t']
            if 0 <= age < sm['life']:
                q = age / sm['life']
                sm['p'] = sm['p'] + sm['v'] * (1 - q * 0.5)
                sc = sm['s0'] + (sm['s1'] - sm['s0']) * (1 - (1 - q) ** 2)
                put(im, sm['img'], sm['p'][0], sm['p'][1], 0, sc, alpha=sm.get('a', 0.8) * (1 - q) ** 1.3)
        shadow(im, fruit_x, GROUND + 2, 150 * max(1.0, k ** 0.5), 26)
        for a in ants:                                        # ants
            if a['dead'] is not None and death != 'squash' and 'img_last' in a:
                if 0 <= f - a['dead'] - 1 < AD.LENGTH[death]:
                    AD.draw(put, im, a['death'], f - a['dead'] - 1, a['x'], GROUND, a['img_last'], ANT_SCALE)
                continue
            if a['dead'] is not None and f - a['dead'] < 3 and 'img_last' in a:
                q = f - a['dead']
                sy, sx = [0.62, 0.34, 0.14][q], [1.12, 1.22, 1.28][q]
                il = a['img_last']
                sq = il.resize((max(1, int(il.width * sx)), max(1, int(il.height * sy))), Image.LANCZOS)
                im.alpha_composite(sq, (int(a['x'] - sq.width / 2), int(GROUND - ant_bottom * sy)))
                continue
            if f < a['t0'] or a['dead'] is not None:
                continue
            a['x'] -= ant_speed
            a['x'] += a['kb']
            a['kb'] *= 0.5
            fr_ = ant_frames[((f - a['t0']) // 2) % 8]
            shadow(im, a['x'], GROUND + 2, fr_.width * 0.75, 20)
            img = fr_
            if a['flash'] > 0:
                arr = np.asarray(img).astype(float)
                arr[..., :3] = arr[..., :3] * 0.5 + 255 * 0.5
                img = Image.fromarray(arr.astype(np.uint8), 'RGBA')
                a['flash'] -= 1
            im.alpha_composite(img, (int(a['x'] - img.width / 2), int(GROUND - ant_bottom)))
            a['img_w'] = img.width
            a['img_last'] = fr_
        im.alpha_composite(crops[plan[f]], (int(round(x0 + off[0])), int(round(y0 + off[1]))))   # the fruit
        for s in shells:                                      # shells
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
            put(im, shell_img, s['p'][0], s['p'][1], s['ang'], 1.0, alpha=fade_end(f))
        for b in bullets:                                     # bullets, rockets, hits
            if b.get('done'):
                continue
            step = b['speed'] if f > b['t'] else b['speed'] * 0.35
            if b['kind'] == 'rocket':
                step *= min(1.0, 0.35 + 0.22 * (f - b['t']))            # the rocket speeds up
                if (f - b['t']) % 2 == 0:
                    smokes.append(dict(p=b['p'] - b['d'] * 40 * k, t=f, s0=0.25, s1=0.7, life=14,
                                       v=np.array([0.0, -0.8]) * k, img=trail_img, a=0.6))
            b['trail'] = ([b['p'].copy()] + b['trail'])[:3]
            b['p'] = b['p'] + b['d'] * step
            target = None
            for a in ants:
                if a['dead'] is None and f >= a['t0'] and 'img_w' in a and b['p'][0] >= a['x'] - a['img_w'] * 0.32:
                    target = a
                    break
            if target is not None:
                b['done'] = True
                hp = np.array([target['x'] - target['img_w'] * 0.26, b['p'][1] + rng.uniform(-6, 6)])
                if b['kind'] == 'rocket':
                    booms.append(dict(p=hp + np.array([20, -30]), t=f))
                    kill(target, f, hp)
                    continue
                sparks.append(dict(p=hp, t=f, k=int(rng.integers(4)), ang=rng.uniform(-25, 25)))
                if b['kind'] == 'pellet' and target.get('pellet_t') == f:
                    continue                                    # one shotgun blast counts as one hit
                target['pellet_t'] = f
                target['hits'] += 1
                target['kb'] = 10.0 if b['kind'] != 'pellet' else 22.0
                target['flash'] = 1
                if target['hits'] >= plan_cfg['kills']:
                    kill(target, f)
                continue
            if b['p'][0] > SCENE_W + 300:
                b['done'] = True
                continue
            if b['kind'] == 'pellet':
                for j, tp in enumerate(b['trail']):
                    put(im, bullet_img, tp[0], tp[1], 0, 0.9, alpha=0.45 - 0.13 * j)
                put(im, bullet_img, b['p'][0], b['p'][1], 0, 1.0)
            elif b['kind'] == 'rocket':
                put(im, rocket[f % 4], b['p'][0], b['p'][1], b['ang'], 1.0, anchor=(0.72, 0.5))
            else:
                put(im, bullet_img, b['p'][0], b['p'][1], b['ang'], 1.0, anchor=(1.0, 0.5))
        for sp in sparks:
            age = f - sp['t']
            if 0 <= age < 5:
                put(im, hit_strips[sp['k']][age], sp['p'][0], sp['p'][1], sp['ang'], 1.0)
        for bm in booms:
            age = f - bm['t']
            if 0 <= age < 14:
                put(im, expl[age], bm['p'][0], bm['p'][1], 0, 1.0)
        if on_frame is not None:                            # stream it out instead of keeping every frame
            on_frame(f, im)
            continue
        frames_out.append(im if transparent else im.convert('RGB'))
    if transparent or on_frame is not None:
        main.full = frames_out
        return frames_out
    if view is not None:
        box, ow = view
        main.full = frames_out
        main.view = [f_.crop(box).resize((ow, int(round(ow * (box[3] - box[1]) / (box[2] - box[0])))), Image.LANCZOS)
                     for f_ in frames_out]
        return main.view
    wide = [f_.resize((int(SCENE_W * OUT_SCALE), int(SCENE_H * OUT_SCALE)), Image.LANCZOS) for f_ in frames_out]
    save_gif(wide, out_path, duration=40)
    cx0 = max(0, int(fruit_x - 260))
    box = (cx0, GROUND - 330, cx0 + 760, GROUND + 50)
    close = [f_.crop(box).resize((int(760 * 0.75), int(380 * 0.75)), Image.LANCZOS) for f_ in frames_out]
    save_gif(close, out_path.replace('.gif', '_closeup.gif'), duration=40)
    main.close = close
    main.full = frames_out
    main.close_box = box
    return wide


if __name__ == '__main__':
    fruit, gun, out = sys.argv[1], sys.argv[2], sys.argv[3]
    fr = main(fruit, gun, out, fruit_x={'rpg': 380, 'sniper': 300}.get(gun, 250))
    print(out, fr[0].size, len(fr))
