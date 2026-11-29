"""Game strips of the chosen ant death (pops apart) for all four ant types, 4 random variants each.

Rendered at the same pixel scale as each ant's walk strip and facing right like the other ant strips (mirror for
left). Frame 0 is the ant squashed by the last hit, frames 1-3 a white poof hides it while it bursts, then its head,
body parts and legs fly out spinning with juice drops, bounce once on the floor and fade (the queen's crown pops off
too). The last frame is empty. 24 fps. Start the ant's juice splash on frame 1, centred where the ant stood."""
import json
import os
import sys
import numpy as np
from PIL import Image

sys.path.insert(0, '/home/claude/scripts')
import ant_death as AD
from shoot_preview import put

OUT = '/home/claude/squished_assets/anim_export/ant_death'
VARIANTS = 4
FRAMES = AD.LENGTH['pieces']


def render(kind, seed):
    walk = AD.walk_frame(kind, 0).transpose(Image.FLIP_LEFT_RIGHT)      # rendered facing left, mirrored at the end
    al = np.asarray(walk)[..., 3] > 40
    rows_ = np.where(al.any(1))[0]
    body_h = int(rows_.max() - rows_.min() + 1)
    flyer = kind in AD.FLYERS
    W, H = int(walk.width * 3.4), int(walk.height * (3.4 if flyer else 2.8))
    floor = H - int(walk.height * 0.35)
    ground = floor - (body_h if flyer else 0)        # a butterfly is shot about one body height above the floor
    x = W / 2
    st = AD.start('pieces', np.random.default_rng(seed), 1.0, kind=kind, extra=AD.EXTRA.get(kind, ()))
    frames = []
    for k in range(FRAMES):
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        AD.draw(put, im, st, k, x, ground, walk, 1.0, floor=floor)
        frames.append(im.transpose(Image.FLIP_LEFT_RIGHT))
    return frames, x, ground, floor


def main():
    os.makedirs(OUT, exist_ok=True)
    info = {}
    kinds = sys.argv[1:] or list(AD.KINDS)
    if os.path.exists(f'{OUT}/ant_death.json'):
        info = json.load(open(f'{OUT}/ant_death.json'))
    for kind in kinds:
        order = (list(AD.KINDS) + list(AD.NEW_KINDS)).index(kind)
        sets = [render(kind, 100 * (order + 1) + v) for v in range(VARIANTS)]
        W, H = sets[0][0][0].size
        cx, ground, floor = W - sets[0][1], sets[0][2], sets[0][3]
        al = np.zeros((H, W), bool)
        for frames, _, _, _ in sets:
            for f in frames:
                al |= np.asarray(f)[..., 3] > 6
        ys, xs = np.where(al)
        half = int(np.ceil(max(cx - xs.min(), xs.max() - cx))) + 4
        x0, y0 = int(round(cx)) - half, max(0, int(ys.min()) - 4)
        y1 = min(H, int(round(floor)) + 30)
        y1 = max(y1, int(ys.max()) + 5)
        fw, fh = 2 * half, y1 - y0
        files = []
        for v, (frames, _, _, _) in enumerate(sets):
            sheet = Image.new('RGBA', (fw * FRAMES, fh), (0, 0, 0, 0))
            for i, f in enumerate(frames):
                sheet.alpha_composite(f.crop((x0, y0, x0 + fw, y0 + fh)), (i * fw, 0))
            name = (f'ant_{kind}' if kind in AD.KINDS else kind) + f'_death_{v}.png'
            sheet.save(f'{OUT}/{name}', optimize=True)
            files.append(name)
        key = f'ant_{kind}' if kind in AD.KINDS else kind
        info[key] = dict(files=files, frames=FRAMES, fps=24, frame_size=[fw, fh],
                         ground_y=int(round(ground - y0)), center_x=half, splash_frame=1)
        if floor != ground:
            info[key]['floor_y'] = int(round(floor - y0))
            info[key]['note'] = 'shot in the air: ground_y is where it was, the pieces fall to floor_y'
        print(kind, 'frame', (fw, fh), 'ground', int(round(ground - y0)), 'floor', int(round(floor - y0)))
    json.dump(info, open(f'{OUT}/ant_death.json', 'w'), indent=1)
    return info


if __name__ == '__main__':
    main()
