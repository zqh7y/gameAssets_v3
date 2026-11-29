"""Exports the game art for the quick web play-test (play_web/): every strip pre-scaled to its size on the 1080 x 1920
main screen, plus manifest.json with frame counts, frame sizes, fps and anchor points (in screen px).
Sizes follow CLAUDE.md: scene px -> screen px = 1080 / 2372; the cherry's art is at scene scale, the other units at
their unit scale / 0.221 of it (the ants at half size)."""
import json
import os
import shutil
import sys
import numpy as np
from PIL import Image

sys.path.insert(0, '/home/claude/scripts')
import kitchen_anim as KA

A = '/home/claude/squished_assets/'
X = A + 'anim_export/'
OUT = '/home/claude/play_web/assets/'
F = 1080 / 2372                                          # scene px -> screen px (the cherry's art)
UNIT = {'cherry': F, 'ant_small': F * 0.5 * 0.260 / 0.221, 'ant_fast': F * 0.5 * 0.220 / 0.221,
        'butterfly': F * 0.181 / 0.221}
M = {}


def load(path):
    return Image.open(path).convert('RGBA')


def strip(src, frames, k, name):
    """resize every frame of a strip by k (whole pixels per frame) and save it"""
    im = load(src)
    fw, fh = im.width // frames, im.height
    nw, nh = max(1, round(fw * k)), max(1, round(fh * k))
    out = Image.new('RGBA', (nw * frames, nh))
    for i in range(frames):
        out.alpha_composite(im.crop((i * fw, 0, (i + 1) * fw, fh)).resize((nw, nh), Image.LANCZOS), (i * nw, 0))
    out.save(OUT + name + '.png', optimize=True)
    return dict(file=name + '.png', frames=frames, fw=nw, fh=nh, sx=nw / fw, sy=nh / fh, src_fw=fw, src_fh=fh)


def feet_and_centre(src, frames):
    """the lowest opaque row (the feet) and the middle of the opaque area, over all frames, in source px"""
    a = np.asarray(load(src))[..., 3] > 40
    fw = a.shape[1] // frames
    ys, xs = [], []
    for i in range(frames):
        f = a[:, i * fw:(i + 1) * fw]
        r, c = np.nonzero(f)
        ys.append(r.max()); xs += [c.min(), c.max()]
    return max(ys), (min(xs) + max(xs)) / 2


def body_size(src, frames, k):
    """the opaque box of frame 0 on screen (w, h): the real body, without the frame's empty padding"""
    a = np.asarray(load(src))[..., 3] > 40
    fw = a.shape[1] // frames
    r, c = np.nonzero(a[:, :fw])
    return [round((c.max() - c.min() + 1) * k, 1), round((r.max() - r.min() + 1) * k, 1)]


def unit_strips():
    for kind, walk, attack in (('ant_small', ('ant_small_walk.png', 8, 12), ('ant_small_bite.png', 8, 12)),
                               ('ant_fast', ('ant_fast_walk.png', 8, 18), ('ant_fast_bite.png', 8, 12)),
                               ('butterfly', ('butterfly_fly.png', 8, 18), ('butterfly_drink.png', 12, 12))):
        k = UNIT[kind]
        e = {}
        for role, (fn, n, fps) in (('walk', walk), ('attack', attack)):
            s = strip(X + fn, n, k, f'{kind}_{role}')
            feet, cx = feet_and_centre(X + fn, n)
            s.update(fps=fps, ax=round(cx * s['sx'], 1), ay=round(feet * s['sy'], 1))
            e[role] = s
        e['body'] = body_size(X + walk[0], walk[1], k)
        if kind == 'butterfly':                           # it drinks sitting on the cherry: perch point
            e['attack'].update(ax=round(172 * e['attack']['sx'], 1), ay=round(348 * e['attack']['sy'], 1))
        dj = json.load(open(X + 'ant_death/ant_death.json'))[kind]
        deaths = []
        for v in range(2):
            s = strip(X + 'ant_death/' + dj['files'][v], dj['frames'], k, f'{kind}_death_{v}')
            s.update(fps=dj['fps'], ax=round(dj['center_x'] * s['sx'], 1), ay=round(dj['ground_y'] * s['sy'], 1))
            if 'floor_y' in dj:
                s['floor_dy'] = round((dj['floor_y'] - dj['ground_y']) * s['sy'], 1)
            deaths.append(s)
        e['deaths'] = deaths
        sp = []
        for v in range(8):
            im = load(X + f'death_splashes/{kind}_splash_{v}.png')
            n = max(1, round(im.width * k))
            im.resize((n, n), Image.LANCZOS).save(OUT + f'{kind}_splash_{v}.png', optimize=True)
            sp.append(dict(file=f'{kind}_splash_{v}.png', size=n))
        e['splashes'] = sp
        M[kind] = e


def new_enemy_strips():
    """the enemies approved Nov 29 (scripts/new_enemy_anim.py made their strips): walk, attack, deaths, splashes"""
    N = X + 'new_enemies/'
    J = json.load(open(N + 'new_enemies.json'))
    for kind, m in J.items():
        k = m['on_screen']
        e = dict(style=m['style'])
        w = m['walk']
        s = strip(N + w['file'], w['frames'], k, f'{kind}_walk')
        feet, cx = feet_and_centre(N + w['file'], w['frames'])
        s.update(fps=w['fps'], ax=round(cx * s['sx'], 1), ay=round(feet * s['sy'], 1))
        e['walk'] = s
        a = m['attack']                                   # same canvas as the walk: same anchor, so no jump
        s = strip(N + a['file'], a['frames'], k, f'{kind}_attack')
        s.update(fps=a['fps'], ax=e['walk']['ax'], ay=e['walk']['ay'], hit_frame=a['hit_frame'])
        e['attack'] = s
        e['body'] = body_size(N + w['file'], w['frames'], k)
        d = m['death']
        deaths = []
        for v, fn in enumerate(d['files']):
            s = strip(N + fn, d['frames'], k, f'{kind}_death_{v}')
            s.update(fps=d['fps'], ax=round(d['center_x'] * s['sx'], 1), ay=round(d['ground_y'] * s['sy'], 1),
                     splash_frame=d['splash_frame'])
            if d['floor_y'] != d['ground_y']:
                s['floor_dy'] = round((d['floor_y'] - d['ground_y']) * s['sy'], 1)
            deaths.append(s)
        e['deaths'] = deaths
        sp = []
        for v in range(8):
            im = load(X + f'death_splashes/{kind}_splash_{v}.png')
            n = max(1, round(im.width * k))
            im.resize((n, n), Image.LANCZOS).save(OUT + f'{kind}_splash_{v}.png', optimize=True)
            sp.append(dict(file=f'{kind}_splash_{v}.png', size=n))
        e['splashes'] = sp
        M[kind] = e


def cherry():
    k = UNIT['cherry']
    j = json.load(open(X + 'shoot/cherry_ak47.json'))
    idle = strip(X + 'shoot/cherry_ak47_idle.png', 1, k, 'cherry_idle')
    shoot = strip(X + 'shoot/cherry_ak47_shoot.png', 6, k, 'cherry_shoot')
    a = np.asarray(load(X + 'shoot/cherry_ak47_idle.png'))[..., 3] > 80
    cx = j['body_center_x']
    rows = [y for y in range(a.shape[0]) if a[y, cx - 70:cx + 70].sum() > 70]   # the body, not the stem
    pts = lambda p: [round(p[0] * k, 1), round(p[1] * k, 1)]
    M['cherry'] = dict(idle=idle, shoot=shoot, ax=round(cx * k, 1), ay=round(j['ground_y'] * k, 1),
                       head_top=round(min(rows) * k, 1), top=round(np.nonzero(a.any(axis=1))[0].min() * k, 1),
                       idle_pts=dict(muzzle=pts(j['idle']['muzzle']), eject=pts(j['idle']['eject'])),
                       shoot_pts=[dict(muzzle=pts(f['muzzle']), eject=pts(f['eject']), angle=f['angle']) for f in j['shoot']],
                       bullet_speed=round(j['bullet']['speed_px_per_s'] * k), smoke=j['smoke'],
                       shell=dict(j['shell'], start_velocity_px_per_s=[v * k for v in j['shell']['start_velocity_px_per_s']],
                                  random_px_per_s=[v * k for v in j['shell']['random_px_per_s']],
                                  gravity_px_per_s2=j['shell']['gravity_px_per_s2'] * k))
    fx = {}
    for n in ('ak47_bullet', 'ak47_shell', 'ak47_smoke'):
        im = load(X + f'shoot/fx/{n}.png')
        im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
        im.save(OUT + n + '.png', optimize=True)
        fx[n] = dict(file=n + '.png', w=im.width, h=im.height)
    fx['sparks'] = [dict(strip(X + f'shoot/fx/hit_spark_{v}.png', 5, k, f'hit_spark_{v}'), fps=24) for v in range(4)]
    M['fx'] = fx


def ui():
    U = A + 'ui/main_screen/'
    for p in ('panels/pill_dark', 'panels/bottom_panel_board', 'panels/upgrade_card', 'buttons/button_green',
              'buttons/button_grey', 'buttons/skill_slot_add', 'buttons/skill_slot_locked', 'buttons/button_auto',
              'icons/seed', 'icons/sugar_cube', 'icons/stat_damage', 'icons/stat_hp', 'icons/stat_hp_regen',
              'icons/stat_fire_rate', 'icons/stat_crit_chance', 'icons/stat_crit_damage'):
        shutil.copy(U + p + '.png', OUT + os.path.basename(p) + '.png')
    L = A + 'ui/stage_banner/gemini/line/'
    for n in ('node_filled', 'node_current', 'node_empty', 'bar', 'flag'):
        shutil.copy(L + n + '.png', OUT + 'line_' + n + '.png')
    b = np.asarray(load(L + 'bar.png')).astype(np.float32)           # the red filled bar, as stage_hud.bar_filled()
    mn = b[..., :3].min(-1)
    w = np.clip((mn - 120) / 120.0, 0, 1)[..., None]
    shade = 0.86 + 0.14 * (b[..., :3].mean(-1, keepdims=True) / 255.0)
    b[..., :3] = b[..., :3] * (1 - w) + np.array([214.0, 83.0, 89.0]) * shade * w
    Image.fromarray(np.clip(b, 0, 255).astype(np.uint8), 'RGBA').save(OUT + 'line_bar_filled.png')
    shutil.copy(A + 'ui/stage_banner/fonts/lilita-one-latin-400-normal.woff', OUT + 'lilita.woff')
    sp = load(X + 'death_splashes/cherry_splash_3.png')
    sp.resize((700, 700), Image.LANCZOS).save(OUT + 'floor_splash.png', optimize=True)


def mutations():
    """the enemy mutation art (squished_assets/ui/mutations), sized for the 1080-wide screen"""
    U = A + 'ui/mutations/'
    names = ['speedy', 'shield', 'split', 'armor', 'regen', 'giant', 'swarm', 'dodge', 'rage', 'jump', 'ghost', 'bomb']
    for n in names:
        im = load(U + f'icons/mut_{n}.png')
        k = 150 / max(im.size)
        im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS).save(OUT + f'mut_{n}.png', optimize=True)
    for n, side in (('mutation_tile', 160), ('shield_bubble', 300)):
        im = load(U + n + '.png')
        kk = side / max(im.size)
        im.resize((round(im.width * kk), round(im.height * kk)), Image.LANCZOS).save(OUT + n + '.png', optimize=True)
    M['mutations'] = dict(names=names)
    ex = strip(X + 'shoot/fx/explosion.png', 14, 0.62, 'explosion')
    ex.update(fps=24)
    M['fx']['explosion'] = ex


def kitchen():
    room = KA.frame(2.0)
    ks = 1080 / KA.W
    big = room.resize((1080, round(KA.H * ks)), Image.LANCZOS).crop((0, 0, 1080, 558))
    big.convert('RGB').save(OUT + 'kitchen.jpg', quality=90)
    M['kitchen'] = dict(file='kitchen.jpg', ground_y=round(KA.lay['ground_y'] * ks, 1), h=558)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    kitchen()
    cherry()
    unit_strips()
    new_enemy_strips()
    ui()
    mutations()
    json.dump(M, open(OUT + 'manifest.json', 'w'), indent=1)
    total = sum(os.path.getsize(OUT + f) for f in os.listdir(OUT))
    print('files', len(os.listdir(OUT)), 'total KB', total // 1024)
    print(json.dumps({k: M[k] for k in ('kitchen',)}), M['cherry']['ax'], M['cherry']['ay'], M['cherry']['head_top'],
          M['cherry']['top'], M['cherry']['bullet_speed'])
    for kind in ('ant_small', 'ant_fast', 'butterfly'):
        e = M[kind]
        print(kind, {r: (e[r]['fw'], e[r]['fh'], e[r]['ax'], e[r]['ay']) for r in ('walk', 'attack')},
              [(d['fw'], d['fh']) for d in e['deaths']], e['splashes'][0]['size'])
