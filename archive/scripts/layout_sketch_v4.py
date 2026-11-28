"""Connected-shape layout sketch for Gemini: every group of touching bush tiles is drawn
as ONE bush shape, every group of touching crate tiles as ONE crate wall."""
import sys
import numpy as np
import cv2
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

out = sys.argv[1]
HALF = [
    ".......",  # 0
    ".......",  # 1
    ".......",  # 2
    "XXX....",  # 3  crate walls at the sides
    ".......",  # 4
    ".......",  # 5
    "..BXBBB",  # 6  tall bush | wall | wide bush block | wall | tall bush
    "..BXBBB",  # 7
    ".......",  # 8
    ".......",  # 9
    ".......",  # 10
    "..BXBBB",  # 11
    "..BXBBB",  # 12
    ".......",  # 13
    ".......",  # 14
    "..XX...",  # 15 L walls
    "..XBBBB",  # 16 long hedge between the L walls
    ".......",  # 17
    ".......",  # 18
    ".......",  # 19
    ".......",  # 20
    ".......",  # 21
    ".......",  # 22
]
grid = [r[:6] + r[6] + r[:6][::-1] for r in HALF]
COLS, ROWS = 13, 23
W, H = 1080, 1920
T = W / COLS
Y0 = (H - ROWS * T) / 2


def disk(r):
    y, x = np.ogrid[-r:r + 1, -r:r + 1]
    return x * x + y * y <= r * r


def tile_rect(r, c, inset=0):
    x0 = int(round(c * T)) + inset
    x1 = int(round((c + 1) * T)) - inset
    y0 = int(round(Y0 + r * T)) + inset
    y1 = int(round(Y0 + (r + 1) * T)) - inset
    return x0, y0, x1, y1


def group_mask(cells, inset):
    m = np.zeros((H, W), bool)
    for r, c in cells:
        x0, y0, x1, y1 = tile_rect(r, c)
        m[y0:y1, x0:x1] = True
    return ndi.binary_erosion(m, disk(inset)) if inset else m


def groups(letter):
    a = np.array([[ch == letter for ch in row] for row in grid])
    lab, n = ndi.label(a)  # 4-connectivity
    return [list(zip(*np.where(lab == i))) for i in range(1, n + 1)]


# ---- floor: white with a very faint checker
img = np.full((H, W, 3), 255, np.uint8)
for r in range(ROWS):
    for c in range(COLS):
        if (r + c) % 2:
            x0, y0, x1, y1 = tile_rect(r, c)
            img[y0:y1, x0:x1] = 247

BLACK = np.array([25, 25, 25], np.uint8)


def paint(mask, color):
    img[mask] = color


# ---- bushes: one shape per group, scalloped outer edge, single outline
rb = int(T * 0.23)
for cells in groups("B"):
    m0 = group_mask(cells, 3)
    core = ndi.binary_erosion(m0, disk(rb))
    cont, _ = cv2.findContours(core.astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    bumps = np.zeros((H, W), np.uint8)
    rng = np.random.default_rng(len(cells) * 7 + cells[0][0])
    for cnt in cont:
        pts = cnt[:, 0, :]
        step = int(T * 0.30)
        for i in range(0, len(pts), step):
            x, y = pts[i]
            rr = int(rb * rng.uniform(0.85, 1.05))
            cv2.circle(bumps, (int(x), int(y)), rr, 1, -1)
    m = core | bumps.astype(bool)
    for r, c in cells:  # touch neighbouring crates: run the bush under them
        x0, y0, x1, y1 = tile_rect(r, c)
        for dr, dc in ((0, -1), (0, 1), (-1, 0), (1, 0)):
            rr2, cc2 = r + dr, c + dc
            if 0 <= rr2 < ROWS and 0 <= cc2 < COLS and grid[rr2][cc2] == 'X':
                if dc == -1: m[y0 + 6:y1 - 6, x0 - 10:x0 + rb + 6] = True
                if dc == 1: m[y0 + 6:y1 - 6, x1 - rb - 6:x1 + 10] = True
                if dr == -1: m[y0 - 10:y0 + rb + 6, x0 + 6:x1 - 6] = True
                if dr == 1: m[y1 - rb - 6:y1 + 10, x0 + 6:x1 - 6] = True
    m = ndi.binary_closing(m, disk(10))
    outline = ndi.binary_dilation(m, disk(6)) & ~m
    paint(m, (95, 186, 72))
    down = np.zeros_like(m)
    down[:-16] = m[16:]
    paint(m & ~down, (58, 138, 52))  # darker lower leaves
    up = np.zeros_like(m)
    up[10:] = m[:-10]
    paint(m & ~up & down, (140, 214, 98))  # light tips on top
    paint(outline, BLACK)

# ---- crate walls
for cells in groups("X"):
    m = group_mask(cells, 4)
    m = ndi.binary_opening(m, disk(3))
    outline = ndi.binary_dilation(m, disk(6)) & ~m
    paint(m, (217, 168, 108))
    shifted = np.zeros_like(m)
    shifted[:-12] = m[12:]
    strip = m & ~shifted  # bottom side strip along the whole wall
    paint(strip, (168, 118, 66))
    top = m & ~strip
    inner = ndi.binary_erosion(top, disk(12))
    frame_line = inner & ~ndi.binary_erosion(inner, disk(2))
    paint(frame_line, (120, 80, 44))
    pil = Image.fromarray(img)
    d = ImageDraw.Draw(pil)
    for r, c in cells:
        x0, y0, x1, y1 = tile_rect(r, c, 16)
        y1 -= 8
        for off in (-7, 7):
            d.line([(x0 + 2, y1 + off), (x1 + off, y0 - 2)], fill=(120, 80, 44), width=3)
    img = np.array(pil)
    paint(outline, BLACK)

# ---- ant holes
pil = Image.fromarray(img)
d = ImageDraw.Draw(pil)
for c in ():
    x0, y0, x1, y1 = tile_rect(0, c)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2 + 4
    d.ellipse([cx - 36, cy - 22, cx + 36, cy + 22], fill=(200, 160, 112), outline=(25, 25, 25), width=5)
    d.ellipse([cx - 24, cy - 13, cx + 24, cy + 12], fill=(30, 26, 26))
pil.save(out)
print("saved", out)
