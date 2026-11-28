"""Plan overlay for layout 4 (18 x 32 with ponds, logs, mushrooms, rocks, sugar): routes, mushroom jumps,
numbered parts, escape line and start zone.
usage: map_plan4.py map.png out.png"""
import sys
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFont

src, out = sys.argv[1], sys.argv[2]
g = json.load(open(src.replace('.png', '_grid.json')))
CX0, CW, RY0, RH = g['origin'][0], g['tile_w'], g['origin'][1], g['tile_h']
SS = 2
base = Image.open(src).convert('RGBA')
W, H = base.size
ov = Image.new('RGBA', (W * SS, H * SS), (0, 0, 0, 0))
d = ImageDraw.Draw(ov)
BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
INK = (40, 28, 18, 255)


def P(x, y):
    """tile units (column, row; .5 = tile centre) -> supersampled px"""
    return ((CX0 + x * CW) * SS, (RY0 + y * RH) * SS)


def chaikin(pts, n=4):
    for _ in range(n):
        new = [pts[0]]
        for a, b in zip(pts[:-1], pts[1:]):
            new += [(0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]),
                    (0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1])]
        new.append(pts[-1])
        pts = new
    return pts


def route(pts, color, width=9):
    pts = chaikin([P(*p) for p in pts])
    w = width * SS
    d.line(pts, fill=(255, 255, 255, 230), width=w + 6 * SS, joint='curve')
    d.line(pts, fill=color, width=w, joint='curve')
    for p in (pts[0],):
        r = w * 0.9
        d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=color, outline=(255, 255, 255, 230), width=3 * SS)
    # arrow head at the end, pointing along the last segment
    (x0, y0), (x1, y1) = pts[-6], pts[-1]
    ang = np.arctan2(y1 - y0, x1 - x0)
    L, Wd = 44 * SS, 28 * SS
    tip = (x1 + np.cos(ang) * 10 * SS, y1 + np.sin(ang) * 10 * SS)
    left = (tip[0] - L * np.cos(ang) + Wd * np.sin(ang), tip[1] - L * np.sin(ang) - Wd * np.cos(ang))
    right = (tip[0] - L * np.cos(ang) - Wd * np.sin(ang), tip[1] - L * np.sin(ang) + Wd * np.cos(ang))
    d.polygon([tip, left, right], fill=color, outline=(255, 255, 255, 230), width=3 * SS)


def pill(cx, cy, text, size=22, fill=(255, 248, 236, 235), ink=INK):
    f = ImageFont.truetype(BOLD, size * SS)
    tw = d.textlength(text, font=f)
    x, y = P(cx, cy)
    h = size * SS * 1.45
    d.rounded_rectangle([x - tw / 2 - 14 * SS, y - h / 2, x + tw / 2 + 14 * SS, y + h / 2], radius=h / 2,
                        fill=fill, outline=(40, 28, 18, 255), width=3 * SS)
    d.text((x - tw / 2, y - size * SS * 0.62), text, fill=ink, font=f)


def badge(cx, cy, n):
    x, y = P(cx, cy)
    r = 25 * SS
    d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, 245), outline=(40, 28, 18, 255), width=4 * SS)
    f = ImageFont.truetype(BOLD, 28 * SS)
    t = str(n)
    tw = d.textlength(t, font=f)
    d.text((x - tw / 2, y - 28 * SS * 0.62), t, fill=INK, font=f)


SIDE = (47, 128, 237, 235)      # sneaky routes
MID = (235, 87, 87, 235)        # fast route
# escape line
x0, y = P(0, 0.22)
for k in range(0, W * SS, 36 * SS):
    d.line([(k, y), (k + 20 * SS, y)], fill=(255, 255, 255, 220), width=5 * SS)
def jump(p0, p1, color, bulge=1.3, width=9):
    """dashed arc for a mushroom jump, bulging to the right, arrow head at the landing"""
    (x0, y0), (x1, y1) = P(*p0), P(*p1)
    mx, my = (x0 + x1) / 2 + bulge * CW * SS, (y0 + y1) / 2
    ts = np.linspace(0, 1, 120)
    pts = [((1 - t) ** 2 * x0 + 2 * (1 - t) * t * mx + t * t * x1, (1 - t) ** 2 * y0 + 2 * (1 - t) * t * my + t * t * y1) for t in ts]
    w = width * SS
    for k in range(0, len(pts) - 1, 8):
        seg = pts[k:k + 5]
        d.line(seg, fill=(255, 255, 255, 235), width=w + 6 * SS)
    for k in range(0, len(pts) - 1, 8):
        seg = pts[k:k + 5]
        d.line(seg, fill=color, width=w)
    (xa, ya), (xb, yb) = pts[-8], pts[-1]
    ang = np.arctan2(yb - ya, xb - xa)
    L, Wd = 40 * SS, 26 * SS
    tip = (xb + np.cos(ang) * 8 * SS, yb + np.sin(ang) * 8 * SS)
    left = (tip[0] - L * np.cos(ang) + Wd * np.sin(ang), tip[1] - L * np.sin(ang) - Wd * np.cos(ang))
    right = (tip[0] - L * np.cos(ang) - Wd * np.sin(ang), tip[1] - L * np.sin(ang) + Wd * np.cos(ang))
    d.polygon([tip, left, right], fill=color, outline=(255, 255, 255, 230), width=3 * SS)


# sneaky routes: launch bush, low pocket, swim the pond, the log tunnel, bunker, gate bush, side gate
side = [(3.0, 29.6), (3.0, 25.9), (3.0, 22.0), (2.9, 18.6), (2.9, 15.5), (3.0, 13.2), (3.0, 11.3), (3.4, 9.0),
        (4.0, 6.0), (4.0, 3.5), (4.0, 0.45)]
route(side, SIDE, 11)
route([(18 - x, y) for x, y in side], SIDE, 11)
# fast route: launch bush, small mushroom (jump over the centre fence), hideout, big mushroom (jump over the shield)
route([(9.0, 29.6), (9.0, 26.0), (8.2, 24.6), (7.5, 23.7)], MID, 11)
jump((7.5, 23.4), (7.6, 19.6), MID, bulge=-1.1)
route([(7.6, 19.4), (8.4, 18.2), (9.0, 16.0), (9.0, 11.4), (9.0, 10.9)], MID, 11)
jump((9.0, 10.6), (9.0, 5.0), MID, bulge=1.5)
route([(9.0, 4.9), (9.0, 3.5), (9.0, 0.45)], MID, 11)
# numbered parts (left side only where the right side is its mirror)
for n, (cx, cy) in enumerate([(1.5, 3.5), (4.95, 5.2), (10.3, 6.5), (2.3, 8.9), (10.75, 10.0), (1.35, 11.5),
                              (6.0, 12.6), (1.6, 15.5), (10.4, 16.0), (1.5, 19.15), (11.0, 22.0), (10.6, 26.0),
                              (14.0, 29.5)], 1):
    badge(cx, cy, n)
pill(9.0, 1.3, 'ESCAPE', 30)
pill(9.0, 31.0, 'START', 30)
pill(3.6, 28.0, 'SNEAKY', 24, fill=(225, 238, 255, 240))
pill(14.4, 28.0, 'SNEAKY', 24, fill=(225, 238, 255, 240))
pill(9.0, 27.9, 'FAST', 24, fill=(255, 230, 230, 240))

ov = ov.resize((W, H), Image.LANCZOS)
base.alpha_composite(ov)
base.convert('RGB').save(out, optimize=True)
print('saved', out)
