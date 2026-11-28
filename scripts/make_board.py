import sys
from PIL import Image, ImageDraw, ImageFont

out = sys.argv[1]
items = list(zip(sys.argv[2::2], sys.argv[3::2]))  # (path, label)

CELL_W, IMG_H, LABEL_H, PAD = 400, 520, 64, 24
COLS = 3
ROWS = (len(items) + COLS - 1) // COLS
W = COLS * CELL_W + (COLS + 1) * PAD
H = ROWS * (IMG_H + LABEL_H) + (ROWS + 1) * PAD

board = Image.new("RGB", (W, H), "white")
draw = ImageDraw.Draw(board)
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 26)

for i, (path, label) in enumerate(items):
    r, c = divmod(i, COLS)
    x0 = PAD + c * (CELL_W + PAD)
    y0 = PAD + r * (IMG_H + LABEL_H + PAD)
    draw.rounded_rectangle([x0, y0, x0 + CELL_W, y0 + IMG_H], radius=14, fill="#F6F6F6", outline="#DDDDDD", width=2)
    im = Image.open(path).convert("RGBA")
    scale = min((CELL_W - 24) / im.width, (IMG_H - 24) / im.height, 4.0)
    im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.LANCZOS)
    px = x0 + (CELL_W - im.width) // 2
    py = y0 + (IMG_H - im.height) // 2
    board.paste(im, (px, py), im)
    tw = draw.textlength(label, font=font)
    draw.text((x0 + (CELL_W - tw) / 2, y0 + IMG_H + 16), label, fill="#1A1A1A", font=font)

board.save(out, optimize=True)
print(out, board.size)
