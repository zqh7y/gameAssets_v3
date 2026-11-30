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
UNIT = {'cherry': F, 'ant_small': F * 0.5 * 0.260 / 0.221, 'ant_fast': F * 0.5 * 0.220 / 0.221}   # Nov 30: all enemies are ants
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
                               ('ant_fast', ('ant_fast_walk.png', 8, 18), ('ant_fast_bite.png', 8, 12))):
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
    """the mixed ants and the boss ants (scripts/new_enemy_anim.py made their strips): walk, attack, deaths, splashes"""
    for folder, jname in (('ant_enemies', 'ant_enemies.json'), ('bosses', 'bosses.json')):
        enemy_set(X + folder + '/', json.load(open(X + folder + '/' + jname)))


def enemy_set(N, J):
    for kind, m in J.items():
        k = m['on_screen']
        e = dict(style=m['style'])
        w = m['walk']
        s = strip(N + w['file'], w['frames'], k, f'{kind}_walk')
        if m.get('poses'):                                # Nov 30: a boss made from Gemini poses: its anchor is given
            feet, cx = m['feet_y'], m['center_x']
        else:
            feet, cx = feet_and_centre(N + w['file'], w['frames'])
        s.update(fps=w['fps'], ax=round(cx * s['sx'], 1), ay=round(feet * s['sy'], 1))
        if w.get('stomp_frames'):
            s['stomp'] = w['stomp_frames']                # the heavy steps: shake and dust
        e['walk'] = s
        for role in ('attack', 'attack2', 'roar'):        # same canvas as the walk: same anchor, so no jump
            if role not in m:
                continue
            a = m[role]
            s = strip(N + a['file'], a['frames'], k, f'{kind}_{role}')
            s.update(fps=a['fps'], ax=e['walk']['ax'], ay=e['walk']['ay'])
            if 'hit_frame' in a:
                s['hit_frame'] = a['hit_frame']
            e[role] = s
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


# Nov 30: the fruit friends (one per boss beaten) and the cherry's new guns (one every 5 floors). Unit scales from
# CLAUDE.md; every armed strip is exported like the cherry's, with its own bullet, smoke and shell, and its points.
FRIENDS = {'grape_m4a1': 0.200, 'malina_shotgun': 0.238, 'tomato_uzi': 0.221, 'potato_rpg': 0.202, 'avocado_sniper': 0.217,
           'cherry_m4a1': 0.221, 'cherry_shotgun': 0.221, 'cherry_sniper': 0.221}


def armed_units():
    for key, sc in FRIENDS.items():
        fruit, gun = key.split('_', 1)
        k = F * sc / 0.221
        j = json.load(open(X + f'shoot/{key}.json'))
        nf = j['strips']['shoot']['frames']
        idle = strip(X + f'shoot/{key}_idle.png', 1, k, f'{key}_idle')
        shoot = strip(X + f'shoot/{key}_shoot.png', nf, k, f'{key}_shoot')
        a = np.asarray(load(X + f'shoot/{key}_idle.png'))[..., 3] > 80
        cx = j['body_center_x']
        pts = lambda q: [round(q[0] * k, 1), round(q[1] * k, 1)]
        e = dict(idle=idle, shoot=dict(shoot, fps=24), ax=round(cx * k, 1), ay=round(j['ground_y'] * k, 1),
                 top=round(np.nonzero(a.any(axis=1))[0].min() * k, 1),
                 idle_pts=dict(muzzle=pts(j['idle']['muzzle'])),
                 shoot_pts=[dict(muzzle=pts(f['muzzle']), angle=f['angle']) for f in j['shoot']],
                 kick_frames=min(nf, 4), bullet_speed=round(j['bullet']['speed_px_per_s'] * k), smoke=j['smoke'])
        fx = {}
        names = {'bullet': f'{gun}_bullet', 'smoke': f'{gun}_smoke'}
        if gun == 'shotgun':
            names['bullet'] = 'shotgun_pellet'
        for role, n in names.items():
            if gun == 'rpg' and role == 'bullet':
                r = strip(X + 'shoot/fx/rpg_rocket.png', 4, k, f'{key}_bullet')        # the rocket: 4 frames
                fx[role] = dict(file=r['file'], w=r['fw'], h=r['fh'], frames=4)
                continue
            im = load(X + f'shoot/fx/{n}.png')
            im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
            im.save(OUT + f'{key}_{role}.png', optimize=True)
            fx[role] = dict(file=f'{key}_{role}.png', w=im.width, h=im.height, frames=1)
        e['fx'] = fx
        M[key] = e


def ui():
    U = A + 'ui/main_screen/'
    for p in ('panels/pill_dark', 'panels/bottom_panel_board', 'panels/upgrade_card', 'buttons/button_green',
              'buttons/button_grey', 'buttons/skill_slot_add', 'buttons/skill_slot_locked', 'buttons/skill_slot_empty',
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
    # Nov 30: the effect pieces (ui/effects) and the skill icons (ui/skills), all from Gemini
    for n in ('ribbon', 'burst', 'popup_panel', 'juice_drop', 'ice', 'star', 'moon'):   # (the crown: the first boss bar's, not used now)
        shutil.copy(A + f'ui/effects/{n}.png', OUT + f'fx_{n}.png')
    sp = np.asarray(load(A + 'ui/effects/sparkles.png'))               # the biggest star of the sparkle cluster
    from scipy import ndimage as ndi
    lab, n = ndi.label(sp[..., 3] > 20)
    big = 1 + int(np.argmax(ndi.sum(np.ones(lab.shape), lab, range(1, n + 1))))
    sl = ndi.find_objects(lab)[big - 1]
    one = sp[sl].copy(); one[..., 3] = np.where(lab[sl] == big, one[..., 3], 0)
    Image.fromarray(one, 'RGBA').save(OUT + 'fx_sparkle.png')
    drama()
    for n in ('grenade', 'rapid_fire', 'freeze', 'juice_rain', 'heal', 'seed_rush'):
        im = load(A + f'ui/skills/icons/skill_{n}.png')
        k = 160 / max(im.size)
        im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS).save(OUT + f'skill_{n}.png', optimize=True)


def drama():
    """Nov 30: the boss fight and alert pieces from Gemini (ui/drama): the boss health bar with each boss's face in
    its medallion, the striped WARNING band (made long, to scroll), the red WARNING plate, the sunburst, the combo badge,
    the winged banner; and the stomp dust (anim_export/shoot/fx/ground_dust_*)"""
    D = A + 'ui/drama/'
    dj = json.load(open(D + 'drama.json'))
    out = {}
    for n, w in (('boss_bar_frame', 600), ('warning_plate', 440), ('sunburst', 400), ('combo_badge', 270),
                 ('winged_banner', 480)):
        im = load(D + n + '.png')
        k = w / im.width
        im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS).save(OUT + f'fx_{n}.png', optimize=True)
        out[n] = dict(w=round(im.width * k), h=round(im.height * k), k=round(k, 4))
    b, k = dj['boss_bar_frame'], out['boss_bar_frame']['k']
    out['boss_bar_frame'].update(med=dict(cx=round(b['medallion']['cx'] * k, 1), cy=round(b['medallion']['cy'] * k, 1),
                                          r=round(b['medallion']['r'] * k, 1)),
                                 hole=dict(x=round(b['bar']['x'] * k, 1), y=round(b['bar']['y'] * k, 1),
                                           w=round(b['bar']['w'] * k, 1), h=round(b['bar']['h'] * k, 1)))
    band = np.asarray(load(D + 'warning_band.png'))
    per, cap = dj['warning_band']['period'], dj['warning_band']['cap']
    tile = band[:, 3 * per:4 * per]                     # one stripe repeat from the middle, repeated: a long band
    n = 2600 // per
    long = np.concatenate([band[:, :cap]] + [tile] * n + [band[:, -cap:]], 1)
    kb = 64 / band.shape[0]                             # 64 px high on screen
    im = Image.fromarray(long, 'RGBA')
    im = im.resize((round(im.width * kb), 64), Image.LANCZOS)
    im.save(OUT + 'fx_warning_band.png', optimize=True)
    out['warning_band'] = dict(w=im.width, h=64, period=round(per * kb, 3), cap=round(cap * kb, 1))
    faces = json.load(open(D + 'boss_faces.json'))['faces']
    for boss, box in faces.items():
        f = load(A + f'enemies/boss/{boss}.png').crop(tuple(box)).resize((128, 128), Image.LANCZOS)
        f.save(OUT + f'face_{boss}.png', optimize=True)
    for i in range(3):
        shutil.copy(X + f'shoot/fx/ground_dust_{i}.png', OUT + f'fx_dust_{i}.png')
    M['drama'] = out


def mutations():
    """the enemy mutation art (squished_assets/ui/mutations), sized for the 1080-wide screen"""
    U = A + 'ui/mutations/'
    names = ['speedy', 'split', 'armor', 'regen', 'swarm', 'dodge', 'rage', 'jump', 'ghost', 'bomb']   # Shield and Giant: removed (Artem)
    for n in names:
        im = load(U + f'icons/mut_{n}.png')
        k = 150 / max(im.size)
        im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS).save(OUT + f'mut_{n}.png', optimize=True)
    for n, side in (('mutation_tile', 160),):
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
    shutil.rmtree(OUT, ignore_errors=True)                # no leftovers from units that were dropped
    os.makedirs(OUT, exist_ok=True)
    kitchen()
    cherry()
    unit_strips()
    new_enemy_strips()
    armed_units()
    ui()
    mutations()
    json.dump(M, open(OUT + 'manifest.json', 'w'), indent=1)
    total = sum(os.path.getsize(OUT + f) for f in os.listdir(OUT))
    print('files', len(os.listdir(OUT)), 'total KB', total // 1024)
    print(json.dumps({k: M[k] for k in ('kitchen',)}), M['cherry']['ax'], M['cherry']['ay'], M['cherry']['head_top'],
          M['cherry']['top'], M['cherry']['bullet_speed'])
    for kind in ('ant_small', 'ant_fast'):
        e = M[kind]
        print(kind, {r: (e[r]['fw'], e[r]['fh'], e[r]['ax'], e[r]['ay']) for r in ('walk', 'attack')},
              [(d['fw'], d['fh']) for d in e['deaths']], e['splashes'][0]['size'])
