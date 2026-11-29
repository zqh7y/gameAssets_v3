"""Video: every enemy gets shot and pops apart (the exported game strips), with its juice splash, at the sizes they
have next to each other in the clips: small ant and fast ant (ants at half size), the baby mouse and the butterfly.
2 x 2 panels; every enemy shows its 4 different pops in turn. (The strong ant and the queen were dropped, Nov 2026.)"""
import json
import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, '/home/claude/scripts')
from make_videos import encode
from shoot_preview import floor_bg, load_strip, put

E = '/home/claude/squished_assets/anim_export/'
D = E + 'ant_death/'
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/squished_assets/shoot/death_choice/enemy_deaths_all.mp4'
# key in ant_death.json, its walk strip, its game scale (ants at half size, as in every clip), name, splash name
ENEMIES = [('ant_small', 'ant_small_walk.png', 0.5 * 0.260, 'Small ant', 'ant_small'),
           ('ant_fast', 'ant_fast_walk.png', 0.5 * 0.220, 'Fast ant', 'ant_fast'),
           ('mouse', 'mouse_run.png', 0.160, 'Mouse', 'mouse'),
           ('butterfly', 'butterfly_fly.png', 0.181, 'Butterfly', 'butterfly')]
C = 2.85                                    # game px -> board px
PW, PH = 540, 400
BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
info = json.load(open(D + 'ant_death.json'))
font = ImageFont.truetype(BOLD, 22)
bg_full = floor_bg()
panels = []
for key, walk_file, unit, name, splash_name in ENEMIES:
    d = info[key]
    fw, fh = d['frame_size']
    k = unit * C
    strips = [[f.resize((int(fw * k), int(fh * k)), Image.LANCZOS) for f in load_strip(D + n, d['frames'])]
              for n in d['files']]
    walk = load_strip(E + walk_file, 8)
    wk = [f.resize((int(f.width * k), int(f.height * k)), Image.LANCZOS) for f in walk]
    splash = [load_strip(E + f'death_splashes/{splash_name}_splash_{s}_anim.png', 14) for s in (1, 4, 6, 3)]
    splash = [[f.resize((int(f.width * k), int(f.height * k)), Image.LANCZOS) for f in sp] for sp in splash]
    hits = [load_strip(E + f'shoot/fx/hit_spark_{s}.png', 5) for s in range(4)]
    hs = max(0.35, k * 2.2)
    hits = [[f.resize((max(1, int(f.width * hs)), max(1, int(f.height * hs))), Image.LANCZOS) for f in h] for h in hits]
    air = (d.get('floor_y', d['ground_y']) - d['ground_y']) * k      # how high a flyer was when it was shot
    panels.append(dict(name=name, strips=strips, walk=wk, splash=splash, hits=hits, gy=d.get('floor_y', d['ground_y']) * k,
                       cx=d['center_x'] * k, air=air, wf=walk[0].height * k,
                       splash_at=9 if air == 0 else 15))
CYCLE = 44
frames = []
for t in range(CYCLE * 4):
    v, f = divmod(t, CYCLE)
    board = Image.new('RGBA', (2 * PW, 2 * PH))
    for n, P in enumerate(panels):
        pan = bg_full.crop((n * 37, n * 23, n * 37 + PW, n * 23 + PH)).copy()
        ground = PH - 40
        x = PW / 2
        if f >= P['splash_at']:                                  # the splash stays until the end of the cycle
            sp = P['splash'][v]
            k_ = min(13, f - P['splash_at'])
            a = 1.0 if f < CYCLE - 6 else max(0.0, (CYCLE - 1 - f) / 5)
            put(pan, sp[k_], x, ground - P['wf'] * 0.12, 0, 1.0, alpha=a)
        if f < 8:                                                # walking (or flying) in place, hit twice
            w = P['walk'][(f // 2) % 8]
            bottom = np.where((np.asarray(w)[..., 3] > 40).any(1))[0].max()
            feet = ground - P['air']
            pan.alpha_composite(w, (int(x - w.width / 2), int(feet - bottom)))
            for hf in (2, 5):
                if hf <= f < hf + 3:
                    h = P['hits'][(v + hf) % 4][f - hf]
                    pan.alpha_composite(h, (int(x - w.width * 0.40 - h.width / 2 + w.width * 0.8),
                                            int(feet - P['wf'] * 0.45 - h.height / 2)))
        elif f - 8 < len(P['strips'][v]):
            img = P['strips'][v][f - 8]
            pan.alpha_composite(img, (int(x - P['cx']), int(ground - P['gy'])))
        dr = ImageDraw.Draw(pan)
        tw = dr.textlength(P['name'], font=font)
        dr.rounded_rectangle([12, 12, 12 + tw + 24, 48], radius=18, fill=(246, 230, 200, 235), outline=(52, 36, 22, 255), width=3)
        dr.text((24, 16), P['name'], fill=(52, 36, 22, 255), font=font)
        board.alpha_composite(pan, ((n % 2) * PW, (n // 2) * PH))
    d2 = ImageDraw.Draw(board)
    d2.line([PW, 0, PW, 2 * PH], fill=(52, 36, 22, 255), width=4)
    d2.line([0, PH, 2 * PW, PH], fill=(52, 36, 22, 255), width=4)
    frames.append(board.convert('RGB'))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
encode(frames, OUT, loops=1)
frames[CYCLE + 13].save(OUT.replace('.mp4', '.jpg'), quality=85)
print(OUT, frames[0].size, len(frames), round(os.path.getsize(OUT) / 1e6, 2), 'MB')
