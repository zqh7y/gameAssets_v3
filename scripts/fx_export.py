"""Effect sprites for the game, at the same pixel scale as each gun's fruit art (so they need no extra scaling):
bullets, shells, smoke, flashes per gun; the RPG rocket (4-frame flame flicker); the explosion, hit sparks and dust."""
import json
import os
import sys
import numpy as np
from PIL import Image

sys.path.insert(0, '/home/claude/scripts')
import rig_fruit_shoot as SH

FXP = SH.FX
OUT = SH.EXPORT + '/fx'


def scaled(img, width):
    k = width / img.width
    return img.resize((max(1, int(round(img.width * k))), max(1, int(round(img.height * k)))), Image.LANCZOS)


def strip(frames, path):
    w = max(f.width for f in frames)
    h = max(f.height for f in frames)
    sheet = Image.new('RGBA', (w * len(frames), h), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        sheet.alpha_composite(f, (i * w + (w - f.width) // 2, (h - f.height) // 2))
    sheet.save(path, optimize=True)
    return w, h


def faded(img, a):
    arr = np.asarray(img).copy()
    arr[..., 3] = (arr[..., 3] * a).astype(np.uint8)
    return Image.fromarray(arr, 'RGBA')


def main():
    os.makedirs(OUT, exist_ok=True)
    sizes = {}
    rpg_w = None
    for fruit, gun in SH.FRUIT_GUN:
        S = SH.setup(fruit, gun)
        G, w = S['G'], S['w_px']
        k = w / 242.0
        if gun == 'shotgun':
            b = scaled(SH.fx('pellet'), G['bullet_len'] * w * 1.0)
            b.save(f'{OUT}/shotgun_pellet.png')
            sizes['shotgun_pellet.png'] = b.size
        elif gun == 'rpg':
            rpg_w = w
            base = Image.open(FXP + 'rocket_game.png').convert('RGBA')
            frames = []
            for j, fl in enumerate((1.0, 0.86, 1.12, 0.94)):
                # flicker: the flame (left 28% of the sprite) is stretched, the rocket itself stays put
                cut = int(base.width * 0.285)
                flame, body = base.crop((0, 0, cut, base.height)), base.crop((cut, 0, base.width, base.height))
                fs = flame.resize((max(1, int(cut * fl)), base.height), Image.LANCZOS)
                img = Image.new('RGBA', (int(cut * 1.15) + body.width, base.height), (0, 0, 0, 0))
                img.alpha_composite(body, (img.width - body.width, 0))
                img.alpha_composite(fs, (img.width - body.width - fs.width + 6, 0))
                frames.append(scaled(img, G['bullet_len'] * w * img.width / base.width))
            sizes['rpg_rocket.png (4 frames)'] = strip(frames, f'{OUT}/rpg_rocket.png')
        else:
            src = 'bullet_sniper_flying' if gun == 'sniper' else 'tracer'
            b = scaled(SH.fx(src), G['bullet_len'] * w)
            b.save(f'{OUT}/{gun}_bullet.png')
            sizes[f'{gun}_bullet.png'] = b.size
        if G.get('case'):
            c = scaled(SH.fx(G['case']), G['case_len'] * w)
            c.save(f'{OUT}/{gun}_shell.png')
            sizes[f'{gun}_shell.png'] = c.size
        sm = scaled(SH.fx(G['smoke']), 95 * k)
        sm.save(f'{OUT}/{gun}_smoke.png')
        sizes[f'{gun}_smoke.png'] = sm.size
        fl = scaled(SH.fx(G['flash'][0]), G['flash_len'] * w)
        fl.save(f'{OUT}/{gun}_flash.png')
        sizes[f'{gun}_flash.png'] = fl.size
    # explosion for the rocket: 6 drawn stages, 14 frames at 24 fps, each stage growing a little
    stages = [SH.fx(f'explosion_{i}') for i in range(6)]
    big = 0.95 * rpg_w
    order = [(0, 0.55), (0, 0.8), (1, 0.75), (1, 0.9), (2, 0.85), (2, 0.95), (2, 1.0), (3, 0.95), (3, 1.0),
             (3, 1.03), (4, 0.92), (4, 0.95), (5, 0.8), (5, 0.85)]
    ref = max(s.width for s in stages)
    frames = []
    for idx, sc in order:
        img = stages[idx]
        frames.append(scaled(img, big * sc * img.width / ref * 1.6 if idx in (0, 5) else big * sc * img.width / ref))
    sizes['explosion.png (14 frames)'] = strip(frames, f'{OUT}/explosion.png')
    # bullet-hit sparks: 4 shapes, 5-frame pop each
    for i in range(4):
        img = SH.fx(f'hit_{i}')
        fr = [faded(scaled(img, img.width * 0.68 * s), a) for s, a in
              ((0.55, 1.0), (1.0, 1.0), (0.9, 1.0), (0.7, 0.6), (0.45, 0.6))]
        sizes[f'hit_spark_{i}.png (5 frames)'] = strip(fr, f'{OUT}/hit_spark_{i}.png')
    for i in range(3):
        img = SH.fx(f'dust_{i}')
        d = scaled(img, 130)
        d.save(f'{OUT}/ground_dust_{i}.png')
        sizes[f'ground_dust_{i}.png'] = d.size
    json.dump({k: list(v) for k, v in sizes.items()}, open(f'{OUT}/sizes.json', 'w'), indent=1)
    for k_, v in sizes.items():
        print(k_, v)


if __name__ == '__main__':
    main()
