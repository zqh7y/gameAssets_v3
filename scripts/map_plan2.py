"""Plan overlay for layout 2: the three routes, numbered parts, escape line and start zone.
usage: map_plan2.py map.png out.png"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

src, out = sys.argv[1], sys.argv[2]
CX0, CW, RY0, RH = -3.05, 59.55, 3.4, 59.6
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
    L, Wd = 34 * SS, 22 * SS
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
    r = 19 * SS
    d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, 245), outline=(40, 28, 18, 255), width=4 * SS)
    f = ImageFont.truetype(BOLD, 23 * SS)
    t = str(n)
    tw = d.textlength(t, font=f)
    d.text((x - tw / 2, y - 23 * SS * 0.62), t, fill=INK, font=f)


SIDE = (47, 128, 237, 235)      # sneaky routes
MID = (235, 87, 87, 235)        # fast route
# escape line
x0, y = P(0, 0.22)
for k in range(0, W * SS, 36 * SS):
    d.line([(k, y), (k + 20 * SS, y)], fill=(255, 255, 255, 220), width=5 * SS)
# routes (x in tile units: side lanes run up the middle of the 2-wide side bushes and gates)
route([(1.6, 20.6), (1.6, 0.45)], SIDE)
route([(11.4, 20.6), (11.4, 0.45)], SIDE)
route([(6.5, 20.6), (6.5, 7.4), (6.5, 6.9), (4.5, 6.3), (4.5, 4.4), (6.5, 3.7), (6.5, 0.45)], MID)
# numbered parts (left side only; the right side is the mirror)
for n, (cx, cy) in enumerate([(4.5, 2.5), (2.75, 5.0), (7.5, 5.5), (2.75, 8.0), (7.6, 11.0),
                              (2.75, 14.0), (7.6, 17.0), (9.3, 21.0)], 1):
    badge(cx, cy, n)
pill(6.5, 0.95, 'ESCAPE', 22)
pill(6.5, 21.9, 'START', 22)
pill(3.0, 19.6, 'SNEAKY', 18, fill=(225, 238, 255, 240))
pill(10.0, 19.6, 'SNEAKY', 18, fill=(225, 238, 255, 240))
pill(6.5, 19.0, 'FAST', 18, fill=(255, 230, 230, 240))

ov = ov.resize((W, H), Image.LANCZOS)
base.alpha_composite(ov)
base.convert('RGB').save(out, optimize=True)
print('saved', out)
