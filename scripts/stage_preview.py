"""The four side-view battle areas (A-D) with the same fight on each: the cherry fires its AK at small ants that
walk in from the right and pop apart. One transparent render of the fight is laid over every area, so they can be
compared fairly. Output: a still board and one phone video per area."""
import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, '/home/claude/scripts')
import shoot_preview as SP
from make_videos import encode

B = '/home/claude/squished_assets/battle_area/'
AREAS = [('A', 'Backyard garden', 'area_A_garden.png', 675), ('B', 'Vegetable farm', 'area_B_farm.png', 680),
         ('C', 'Forest edge', 'area_C_forest.png', 680), ('D', 'Kitchen counter', 'area_D_kitchen.png', 668)]
K = 0.58                                   # scene px -> background px (the cherry ends up about 23% of the height)
BW, BH = 1376, 768
SP.SCENE_W, SP.SCENE_H = int(BW / K), int(BH / K)
SP.GROUND = int(675 / K)
SP.SPLASH_FLAT = 0.5
OUT_W = 960
BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'

frames = SP.main('cherry', 'ak47', '/tmp/_stage.gif', total=132, fruit_x=330, ants_at=(0, 22, 60),
                 ant_speed=11.0, bursts=[(34, 3), (70, 3), (104, 3)], transparent=True)
print('fight frames', len(frames), frames[0].size)
small = [f.resize((BW, BH), Image.LANCZOS) for f in frames]
os.makedirs(B + 'preview', exist_ok=True)
font = ImageFont.truetype(BOLD, 30)
stills = []
for letter, name, fn, ground in AREAS:
    bg = Image.open(B + fn).convert('RGBA')
    dy = ground - 675

    def over(fr):
        im = bg.copy()
        if dy >= 0:
            im.alpha_composite(fr.crop((0, 0, BW, BH - dy)), (0, dy))
        else:
            im.alpha_composite(fr.crop((0, -dy, BW, BH)), (0, 0))
        return im.convert('RGB')
    out = [over(fr).resize((OUT_W, int(BH * OUT_W / BW)), Image.LANCZOS) for fr in small]
    encode(out, B + f'preview/area_{letter}.mp4', loops=1)
    out[38].save(B + f'preview/area_{letter}.jpg', quality=85)
    stills.append((letter, name, over(small[38])))
    print(letter, name, 'video ok')
# board: 2 x 2 with labels
tw, th = 688, 384
board = Image.new('RGB', (tw * 2 + 30, (th + 56) * 2 + 20), (52, 36, 22))
d = ImageDraw.Draw(board)
for n, (letter, name, st) in enumerate(stills):
    x = 10 + (n % 2) * (tw + 10)
    y = 10 + (n // 2) * (th + 56 + 0)
    board.paste(st.resize((tw, th), Image.LANCZOS), (x, y))
    label = f'{letter}  {name}'
    d.text((x + 6, y + th + 10), label, fill=(246, 230, 200), font=font)
board.save(B + 'battle_areas_options.png', optimize=True)
print('board', board.size)
