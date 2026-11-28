"""Plan overlay for layout 8 (18 x 32, river with 2 side bridges, 2 pairs of ant holes): routes, numbered parts, escape line and start zone.
usage: map_plan8.py map.png out.png"""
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



def tunnel(p0, p1, color=(52, 44, 58, 235), width=8):
    """dashed two-way link between two linked ant holes"""
    (x0, y0), (x1, y1) = P(*p0), P(*p1)
    L = np.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    gap0 = 34 * SS                                   # keep clear of the holes themselves
    dash, skip = 22 * SS, 14 * SS
    t = gap0
    segs = []
    while t < L - gap0:
        t2 = min(t + dash, L - gap0)
        segs.append(((x0 + ux * t, y0 + uy * t), (x0 + ux * t2, y0 + uy * t2)))
        t = t2 + skip
    for a, b in segs:
        d.line([a, b], fill=(255, 255, 255, 220), width=(width + 6) * SS)
    for a, b in segs:
        d.line([a, b], fill=color, width=width * SS)
    for (xa, ya), (xb, yb) in ((segs[0][1], segs[0][0]), (segs[-1][0], segs[-1][1])):
        ang = np.arctan2(yb - ya, xb - xa)
        Lh, Wd = 30 * SS, 19 * SS
        tip = (xb + np.cos(ang) * 6 * SS, yb + np.sin(ang) * 6 * SS)
        left = (tip[0] - Lh * np.cos(ang) + Wd * np.sin(ang), tip[1] - Lh * np.sin(ang) - Wd * np.cos(ang))
        right = (tip[0] - Lh * np.cos(ang) - Wd * np.sin(ang), tip[1] - Lh * np.sin(ang) + Wd * np.cos(ang))
        d.polygon([tip, left, right], fill=color, outline=(255, 255, 255, 220), width=3 * SS)

SIDE = (47, 128, 237, 235)      # sneaky routes
MID = (235, 87, 87, 235)        # fast route
# escape line
x0, y = P(0, 0.22)
for k in range(0, W * SS, 36 * SS):
    d.line([(k, y), (k + 20 * SS, y)], fill=(255, 255, 255, 220), width=5 * SS)
# routes (x in tile units): each lane has its own river crossing and its own gate
side = [(3.0, 29.6), (3.0, 25.9), (2.6, 22.0), (2.4, 18.2), (2.4, 16.0), (3.6, 14.4), (4.0, 13.0), (4.0, 11.4),
        (3.6, 9.0), (4.0, 6.0), (4.0, 3.5), (4.0, 0.45)]
route(side, SIDE, 11)
route([(18 - x, y) for x, y in side], SIDE, 11)
# centre route: no middle bridge any more, so it swings out to a side bridge and back in to the centre gate
route([(9.0, 29.6), (9.0, 22.0), (9.0, 16.0), (7.2, 14.8), (5.0, 14.3), (4.6, 13.0), (4.9, 11.6), (7.4, 10.8),
       (8.6, 9.6), (9.0, 7.7), (8.6, 7.4), (6.5, 6.9), (6.5, 5.0), (8.6, 4.5), (9.0, 4.2), (9.0, 0.45)], MID, 11)
for n, (cx, cy) in enumerate([(1.5, 3.5), (4.95, 5.2), (10.3, 6.5), (2.3, 8.9), (10.4, 10.0), (6.5, 12.9),
                              (10.4, 16.0), (1.3, 15.3), (5.5, 19.0), (11.0, 22.0), (10.6, 26.0), (14.0, 29.5)], 1):
    badge(cx, cy, n)
tunnel((1.5, 10.5), (16.5, 18.5))
tunnel((16.5, 10.5), (1.5, 18.5))
badge(2.45, 11.35, 13)
pill(9.0, 1.3, 'ESCAPE', 30)
pill(9.0, 31.0, 'START', 30)
pill(3.3, 28.0, 'SIDE', 24, fill=(225, 238, 255, 240))
pill(14.7, 28.0, 'SIDE', 24, fill=(225, 238, 255, 240))
pill(9.0, 27.9, 'CENTER', 24, fill=(255, 230, 230, 240))

ov = ov.resize((W, H), Image.LANCZOS)
base.alpha_composite(ov)
base.convert('RGB').save(out, optimize=True)
print('saved', out)
