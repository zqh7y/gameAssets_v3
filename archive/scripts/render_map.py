import sys, os, random
from PIL import Image, ImageDraw, ImageFilter

cut = sys.argv[1]
out = sys.argv[2]
layout_name = sys.argv[3] if len(sys.argv) > 3 else "A"

W, H = 1080, 1920
COLS, ROWS = 13, 23
T = W / COLS
Y0 = (H - ROWS * T) / 2

LAYOUTS = {
"A": [  # left half, cols 0..6 (col 6 = centre); mirrored to 13 columns
 ".......",  # 0  ant nest (holes at 3, 6, 9)
 ".......",  # 1
 ".......",  # 2  escape line above this row
 "XX...X.",  # 3  fence with 3 gates
 ".......",  # 4
 "B......",  # 5
 "BB.X...",  # 6
 "B..X..B",  # 7  ring top
 ".....B.",  # 8  ring sides + crossroad gap in the lane walls
 "B..X..B",  # 9  ring bottom
 "BB.X...",  # 10
 "B......",  # 11
 ".......",  # 12
 "..XX...",  # 13
 "..X..B.",  # 14
 "......B",  # 15
 "B......",  # 16
 "BB..X..",  # 17 start gates
 ".......",  # 18
 "..B....",  # 19 start cover
 ".......",  # 20 start zone
 ".......",  # 21
 ".......",  # 22
],
}

def full_rows(half):
    rows = []
    for r in half:
        left = r[:6]
        rows.append(left + r[6] + left[::-1])
    return rows

grid = full_rows(LAYOUTS[layout_name])
assert all(len(r) == COLS for r in grid) and len(grid) == ROWS

def tile_rect(r, c):
    x0 = c * T; y0 = Y0 + r * T
    return x0, y0, x0 + T, y0 + T

def load(name):
    return Image.open(os.path.join(cut, name + ".png")).convert("RGBA")

def scaled(img, w=None, h=None):
    if w is not None:
        h2 = round(img.height * w / img.width); return img.resize((round(w), h2), Image.LANCZOS)
    w2 = round(img.width * h / img.height); return img.resize((w2, round(h)), Image.LANCZOS)

def tint(img, rgb, a=1.0):
    r, g, b = rgb
    alpha = img.split()[3].point(lambda v: int(v * a))
    solid = Image.new("RGBA", img.size, (r, g, b, 255)); solid.putalpha(alpha); return solid

def shadow(canvas, cx, cy, w, h, strength=38):
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], fill=(0, 0, 0, strength))
    canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(4)))

rng = random.Random(7)
canvas = Image.new("RGBA", (W, H), (255, 255, 255, 255))
d = ImageDraw.Draw(canvas)

# floor checker (covers the margins too)
for r in range(-1, ROWS + 1):
    for c in range(COLS):
        x0, y0, x1, y1 = tile_rect(r, c)
        fill = (255, 255, 255, 255) if (r + c) % 2 == 0 else (243, 243, 243, 255)
        d.rectangle([x0, y0, x1, y1], fill=fill)

# zone lines (dashed, light grey)
def dashed(y, color=(185, 185, 185, 255)):
    x = 8
    while x < W - 8:
        d.line([(x, y), (x + 22, y)], fill=color, width=4); x += 38
dashed(Y0 + 2 * T)          # escape line
dashed(Y0 + 20 * T)         # start line

# grass marks on empty floor
grass = [load(f"grass_{i:02d}") for i in range(1, 11)]
empty = [(r, c) for r in range(ROWS) for c in range(COLS) if grid[r][c] == "." and r not in (0, 1)]
for (r, c) in rng.sample(empty, 42):
    g = tint(scaled(rng.choice(grass), h=T * rng.uniform(0.22, 0.32)), (200, 200, 200))
    x0, y0, x1, y1 = tile_rect(r, c)
    canvas.alpha_composite(g, (int(x0 + rng.uniform(8, T - g.width - 8)), int(y0 + rng.uniform(8, T - g.height - 8))))

# ant holes in the top row
def ant_hole(c):
    x0, y0, x1, y1 = tile_rect(0, c)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2 + 6
    w, h = T * 1.05, T * 0.55
    d.ellipse([cx - w / 2 - 6, cy - h / 2 - 5, cx + w / 2 + 6, cy + h / 2 + 5], fill=(214, 214, 214, 255))
    d.ellipse([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], fill=(26, 26, 26, 255), outline=(10, 10, 10, 255), width=5)
    d.ellipse([cx - w / 2 + 12, cy - h / 2 + 7, cx + w / 2 - 12, cy + h / 2 - 2], fill=(5, 5, 5, 255))
    for k in range(7):
        a = rng.uniform(0, 6.28); rr = rng.uniform(w * 0.55, w * 0.75)
        import math
        px, py = cx + math.cos(a) * rr, cy + math.sin(a) * rr * 0.55
        s = rng.uniform(3, 6); d.ellipse([px - s, py - s, px + s, py + s], fill=(40, 40, 40, 255))
for c in (3, 6, 9):
    ant_hole(c)

# juice splats from earlier kills (under everything else)
splats = [load(f"splat_{i:02d}") for i in range(1, 7)]
for (r, c, col, size, k) in [(11, 5, (163, 23, 43), 1.15, 0), (13, 8, (110, 45, 145), 0.95, 2), (15, 3, (214, 58, 99), 0.9, 3), (12, 7, (163, 23, 43), 0.45, 5)]:
    s = tint(scaled(splats[k], w=T * size), col, 0.92)
    x0, y0, x1, y1 = tile_rect(r, c)
    canvas.alpha_composite(s, (int((x0 + x1) / 2 - s.width / 2), int((y0 + y1) / 2 - s.height / 2)))

# map objects, drawn top to bottom so lower rows overlap upper ones
box_imgs = [load("box_approved"), load("box_2")]
bush_imgs = [load("bush_1"), load("bush_2"), load("bush_3"), load("bush_approved")]
chars = {}  # (r, c) -> (name, height_in_tiles, flip)
for (r, c, name, h, flip) in [
    (1, 3, "ant_small", 0.95, False), (1, 9, "ant_small", 0.95, True), (1, 6, "ant_queen", 1.25, False),
    (4, 2, "ant_fast", 1.0, False), (4, 10, "ant_strong", 1.15, True), (5, 6, "ant_small", 0.95, True),
    (8, 6, "grape", 0.9, False), (14, 1, "grape", 0.9, False), (12, 9, "malina_mini", 0.8, False),
    (20, 3, "malina", 1.05, False), (21, 2, "cherry", 1.05, False), (21, 4, "grape", 0.95, False),
    (22, 5, "grape", 0.95, False), (21, 6, "grape", 0.95, False), (20, 8, "tomato", 1.05, False),
    (22, 9, "potato", 1.1, False), (21, 10, "avocado", 1.2, False), (22, 7, "avocado_pit", 0.6, False),
]:
    chars[(r, c)] = (name, h, flip)

for r in range(ROWS):
    for c in range(COLS):
        x0, y0, x1, y1 = tile_rect(r, c)
        cx = (x0 + x1) / 2
        ch = grid[r][c]
        if ch == "X":
            img = scaled(box_imgs[(r * 3 + c) % 2], w=T * 0.98)
            canvas.alpha_composite(img, (int(cx - img.width / 2), int(y1 - img.height + 2)))
        elif ch == "B":
            img = scaled(bush_imgs[(r * 5 + c * 3) % 4], w=T * 1.2)
            if (r + c) % 2:
                img = img.transpose(Image.FLIP_LEFT_RIGHT)
            canvas.alpha_composite(img, (int(cx - img.width / 2), int(y1 - img.height + 6)))
        if (r, c) in chars:
            name, h, flip = chars[(r, c)]
            src = load(name)
            img = scaled(src, w=T * h) if name.startswith("ant") else scaled(src, h=T * h)
            if flip:
                img = img.transpose(Image.FLIP_LEFT_RIGHT)
            shadow(canvas, cx, y1 - 8, img.width * 0.75, 14)
            canvas.alpha_composite(img, (int(cx - img.width / 2), int(y1 - img.height - 4)))

canvas.convert("RGB").save(out, optimize=True)
small = canvas.convert("RGB").resize((540, 960), Image.LANCZOS)
small.save(out.replace(".png", "_small.png"))
print("saved", out)
