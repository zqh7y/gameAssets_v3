"""Measures the game-ready animation strips for the Godot battle test and writes game/data/unit_meta.json.

For every strip in squished_assets/anim_export: frame count and size, the ground line (lowest drawn row over
all frames) and the body's left/right edges. For each ant bite strip: where the mouth tip is when the
mandibles shut (frame 4). For each fruit bitten strip: the fruit's left edge on every row of each frame,
so an ant can put its mouth right on the bite mark (same idea as eat_preview.py).

usage: python3 scripts/godot_unit_meta.py      (run from the repo root, or from anywhere)"""
import json
import os
import re

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'squished_assets', 'anim_export')
OUT = os.path.join(ROOT, 'game', 'data', 'unit_meta.json')
ALPHA = 40


def frame_count(readme):
    counts = {}
    for line in open(readme):
        m = re.match(r'^(\w+\.png) \| (\d+) \|', line.strip())
        if m:
            counts[m.group(1)] = int(m.group(2))
    return counts


def mouth_tip(a):
    """frontmost point of the jaw at the chomp: rightmost pixel in the lower part of the head"""
    rows = np.where(a.any(1))[0]
    top, bot = rows.min(), rows.max()
    best = None
    for y in range(int(top + 0.42 * (bot - top)), int(top + 0.80 * (bot - top))):
        xs = np.where(a[y])[0]
        if len(xs) and (best is None or xs.max() > best[0]):
            best = (int(xs.max()), int(y))
    return best


def main():
    counts = frame_count(os.path.join(SRC, 'README.txt'))
    meta = {}
    for name, n in sorted(counts.items()):
        img = np.asarray(Image.open(os.path.join(SRC, name)).convert('RGBA'))
        fw = img.shape[1] // n
        frames = [img[:, i * fw:(i + 1) * fw, 3] > ALPHA for i in range(n)]
        union = np.zeros_like(frames[0])
        for f in frames:
            union |= f
        ys, xs = np.where(union)
        entry = dict(frames=n, w=fw, h=int(img.shape[0]), ground=int(ys.max()),
                     left=int(xs.min()), right=int(xs.max()), top=int(ys.min()))
        key = name[:-4]
        if key.endswith('_bite'):
            entry['tip'] = list(mouth_tip(frames[4]))
        if key.endswith('_bitten'):
            edges = []
            for f in frames:
                has = f.any(1)
                edges.append([int(np.argmax(row)) if h else -1 for row, h in zip(f, has)])
            entry['left_edge'] = edges
        meta[key] = entry
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w') as fh:
        json.dump(meta, fh, separators=(',', ':'))
    print('saved', OUT, len(meta), 'strips')


if __name__ == '__main__':
    main()
