"""One GIF with all seven armed fruits firing (the close-up view of each preview), with labels."""
import sys
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, '/home/claude/scripts')
import shoot_preview as SP
from gif_tools import save_gif

OUT = '/home/claude/squished_assets/shoot/all_fruits_shooting.gif'
BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
ITEMS = [('grape', 'm4a1', 'Grape - M4A1'), ('cherry', 'ak47', 'Cherry - AK-47'), ('malina', 'shotgun', 'Malina - Shotgun'),
         ('malina_mini', 'pistol', 'Mini malina - Pistol'), ('tomato', 'uzi', 'Tomato - Uzi'),
         ('potato', 'rpg', 'Potato - RPG'), ('avocado', 'sniper', 'Avocado - Sniper')]
TS = 0.62                      # tile scale of the 570 x 285 close-up
tiles = {}
for fruit, gun, label in ITEMS:
    SP.main(fruit, gun, f'/tmp/_board_{fruit}.gif', fruit_x={'rpg': 380, 'sniper': 300}.get(gun, 250))
    tiles[fruit] = [f.resize((int(f.width * TS), int(f.height * TS)), Image.LANCZOS) for f in SP.main.close]
    print(fruit, len(tiles[fruit]))
tw, th = tiles['grape'][0].size
gap, lab = 8, 26
cols = 4
W = cols * tw + (cols + 1) * gap
H = 2 * (th + lab) + 3 * gap
font = ImageFont.truetype(BOLD, 17)
frames = []
for i in range(len(tiles['grape'])):
    board = Image.new('RGB', (W, H), (52, 36, 22))
    d = ImageDraw.Draw(board)
    for k, (fruit, gun, label) in enumerate(ITEMS):
        r, c = divmod(k, cols)
        if r == 1:
            c_off = (W - (3 * tw + 2 * gap)) // 2 - gap
        else:
            c_off = 0
        x = c_off + gap + c * (tw + gap)
        y = gap + r * (th + lab + gap)
        board.paste(tiles[fruit][i], (x, y))
        tw_ = d.textlength(label, font=font)
        d.text((x + (tw - tw_) / 2, y + th + 3), label, fill=(246, 230, 200), font=font)
    frames.append(board)
save_gif(frames, OUT, duration=40)
import os
print(OUT, (W, H), len(frames), round(os.path.getsize(OUT) / 1e6, 2), 'MB')
frames[13].save('/tmp/board_f13.png')
