import sys
from PIL import Image, ImageDraw
out = sys.argv[1]
HALF = [
 ".......",  # 0  ant holes at 3, 6, 9
 ".......",  # 1
 ".......",  # 2
 "XXX..X.",  # 3  fence: 3-crate walls + single crates, gates in front of the holes
 ".......",  # 4
 "BB.....",  # 5  2x2 corner bushes
 "BB.X...",  # 6  lane walls start
 "...X...",  # 7
 ".....BB",  # 8  3x3 bush ring in the centre
 ".....B.",  # 9
 ".....BB",  # 10
 "...X...",  # 11
 "BB.X...",  # 12
 "BB.....",  # 13
 ".......",  # 14
 "..XX...",  # 15 L walls
 "..X..BB",  # 16 centre hedge
 ".......",  # 17
 "BB.....",  # 18
 "...X...",  # 19 start gates
 ".......",  # 20 start zone
 ".......",  # 21
 ".......",  # 22
]
grid = [r[:6] + r[6] + r[:6][::-1] for r in HALF]
COLS, ROWS = 13, 23
W, H = 1080, 1920
T = W / COLS
Y0 = (H - ROWS * T) / 2
im = Image.new("RGB", (W, H), "white")
d = ImageDraw.Draw(im)
for r in range(ROWS):
    for c in range(COLS):
        x0, y0 = c * T, Y0 + r * T
        ch = grid[r][c]
        fill = {"B": (93, 187, 70), "X": (217, 168, 108)}.get(ch, (255, 255, 255) if (r + c) % 2 == 0 else (240, 240, 240))
        d.rectangle([x0, y0, x0 + T, y0 + T], fill=fill, outline=(200, 200, 200), width=1)
for c in (3, 6, 9):
    x0, y0 = c * T, Y0
    d.ellipse([x0 + 8, y0 + 22, x0 + T - 8, y0 + T - 22], fill=(20, 20, 20))
im.save(out)
print("\n".join(grid))
