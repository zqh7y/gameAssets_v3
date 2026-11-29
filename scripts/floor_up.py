"""The floor-up screen: every time a floor is cleared (after wave 10), the screen goes black and "FLOOR N" slams in,
huge, with effects, for about 2 seconds; then the game comes back with the stage line on the new floor.

Timeline at 24 fps (frames from the start; LEN = 60 frames = 2.5 s, the text is on screen for about 2 s):
   0-6    the game zooms in a little and fades to black; a dark cherry-red glow comes up in the middle
   4-9    "FLOOR" slams in from 2.4x (tilted) down to 1x with a bounce; impact on frame 9: the text shakes and a white
          flash
  10-14   the number slams in from 3x (tilted the other way) with a bounce; impact on frame 14: a big cherry-juice
          splash bursts behind it (the approved splash art), star sparks fly out, a shock ring, a bigger shake, a flash
  15-48   hold: the number breathes, sparkles twinkle around the text, a shine sweeps across FLOOR (frames 24-34),
          dust motes float up
  48-55   the text grows a little and fades, the splash fades
  52-60   the black fades away and the game comes back, zooming back out
The text is drawn in code with Lilita One (the game's font): FLOOR in warm yellow, the number in white, both with the
game's dark outline (#1A1A1A) and a chunky 3D edge underneath (brown under FLOOR, cherry red under the number).
apply(picture, t, floor) draws frame t of it over a game picture of any size."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT = '/home/claude/squished_assets/ui/stage_banner/fonts/lilita-one-latin-400-normal.woff'
A = '/home/claude/squished_assets/anim_export/'
MOTE = '/home/claude/squished_assets/battle_area/kitchen/layers/mote.png'
LEN = 60
INK = (26, 26, 26, 255)
YELLOW, YELLOW_EDGE = (255, 212, 94, 255), (176, 104, 34, 255)
WHITE, RED_EDGE = (255, 255, 255, 255), (170, 30, 48, 255)
SPLASH_V = 3                                # which of the cherry's 8 splashes
FLOOR_HIT, NUM_HIT = 9, 14                  # impact frames
_C = {}


def ease_out(t):
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


def back_out(t, s=1.9):
    """overshoots a little past 1 and settles (the slam's bounce)"""
    t = min(max(t, 0.0), 1.0) - 1
    return 1 + (s + 1) * t ** 3 + s * t ** 2


def strip(path, n):
    if path not in _C:
        im = Image.open(path).convert('RGBA')
        w = im.width // n
        _C[path] = [im.crop((i * w, 0, (i + 1) * w, im.height)) for i in range(n)]
    return _C[path]


def chunky_text(s, size, fill, edge):
    """text with the dark outline and a solid 3D edge under it; also returns the fill-only mask (for the shine)"""
    key = ('txt', s, size, fill, edge)
    if key not in _C:
        f = ImageFont.truetype(FONT, size)
        stroke = max(3, int(size * 0.075))
        depth = max(3, int(size * 0.07))
        x0, y0, x1, y1 = f.getbbox(s, stroke_width=stroke)
        pad = stroke + 4
        W, H = x1 - x0 + 2 * pad, y1 - y0 + depth + 2 * pad
        im = Image.new('RGBA', (W, H))
        d = ImageDraw.Draw(im)
        org = (pad - x0, pad - y0)
        for dy in range(depth, 0, -1):                  # the 3D edge, then the face on top
            d.text((org[0], org[1] + dy), s, font=f, fill=edge, stroke_width=stroke, stroke_fill=INK)
        d.text(org, s, font=f, fill=fill, stroke_width=stroke, stroke_fill=INK)
        mask = Image.new('L', (W, H))
        ImageDraw.Draw(mask).text(org, s, font=f, fill=255)
        _C[key] = (im, mask)
    return _C[key]


def glow(size):
    """the dark cherry-red glow in the middle of the black"""
    if ('glow', size) not in _C:
        W, H = size
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.hypot((xx - W / 2) / (0.62 * max(W, H)), (yy - H / 2) / (0.62 * max(W, H)))
        a = np.clip(1 - r, 0, 1) ** 1.6
        rgb = np.dstack([a * 92, a * 16, a * 26])
        _C[('glow', size)] = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), 'RGB')
    return _C[('glow', size)]


def place(dst, img, cx, cy, scale=1.0, ang=0.0, alpha=1.0):
    if scale <= 0.01 or alpha <= 0.01:
        return
    w, h = max(1, int(round(img.width * scale))), max(1, int(round(img.height * scale)))
    im = img.resize((w, h), Image.LANCZOS) if (w, h) != img.size else img
    if ang:
        im = im.rotate(ang, resample=Image.BICUBIC, expand=True)
    if alpha < 0.999:
        a = np.asarray(im).copy()
        a[..., 3] = (a[..., 3] * alpha).astype(np.uint8)
        im = Image.fromarray(a, 'RGBA')
    dst.alpha_composite(im, (int(round(cx - im.width / 2)), int(round(cy - im.height / 2))))


def splash_centre(img, ang):
    """how far the splash's mass sits from its picture's middle once it is turned (px of the art)"""
    key = ('sc', id(img), round(ang, 1))
    if key not in _C:
        r = img.rotate(ang, resample=Image.BICUBIC, expand=True)
        a = np.asarray(r)[..., 3].astype(np.float32)
        a = np.where(a > 128, 1.0, 0.0)
        ys, xs = np.nonzero(a)
        _C[key] = (xs.mean() - r.width / 2, ys.mean() - r.height / 2)
    return _C[key]


def shake(t, H):
    dx = dy = 0.0
    for hit, amp in ((FLOOR_HIT, 0.018), (NUM_HIT, 0.03)):
        k = t - hit
        if 0 <= k < 10:
            e = amp * H * np.exp(-k / 2.6)
            dx += e * np.sin(37.0 * (k + 1))
            dy += e * np.cos(29.0 * (k + 1))
    return dx, dy


def apply(picture, t, floor, seed=3):
    """frame t (0..LEN-1) of the floor-up screen over a game picture (RGB); returns a new RGB picture"""
    if not 0 <= t < LEN:
        return picture
    W, H = picture.size
    rng = np.random.default_rng(seed + 1000 * floor)
    # the game under it: zooms in a little going out, back out coming in
    if t < 7:
        z = 1 + 0.05 * ease_out(t / 6)
    elif t >= 52:
        z = 1 + 0.05 * (1 - ease_out((t - 52) / 7))
    else:
        z = 1.05
    if t < 7 or t >= 52:
        zw, zh = W / z, H / z
        game = picture.resize((W, H), Image.LANCZOS, box=((W - zw) / 2, (H - zh) / 2, (W + zw) / 2, (H + zh) / 2))
    else:
        game = None
    black = ease_out(t / 6) if t < 7 else (1 - ease_out((t - 52) / 7)) if t >= 52 else 1.0
    bg = glow((W, H)) if game is None else Image.blend(game, glow((W, H)), black)
    out = bg.convert('RGBA')
    fg = Image.new('RGBA', (W, H))
    size = int(min(0.33 * H, 0.17 * W))
    for _ in range(2):                                  # big, but always fits the screen (floor 100 too)
        word, wmask = chunky_text('FLOOR', size, YELLOW, YELLOW_EDGE)
        num, _ = chunky_text(str(floor), int(size * 1.32), WHITE, RED_EDGE)
        gap = size * 0.22
        total = word.width + gap + num.width
        if total <= 0.88 * W:
            break
        size = int(size * 0.88 * W / total)
    sx, sy = shake(t, H)
    cy = H * 0.5 + sy
    wx = W / 2 - total / 2 + word.width / 2 + sx
    nx = W / 2 + total / 2 - num.width / 2 + sx
    exit_k = ease_out((t - 48) / 7) if t >= 48 else 0.0
    text_alpha = 1 - exit_k
    grow = 1 + 0.12 * exit_k
    # the juice splash behind the number
    if t >= NUM_HIT:
        sp = strip(A + f'death_splashes/cherry_splash_{SPLASH_V}_anim.png', 14)
        k = min(13, t - NUM_HIT)
        sc = 2.7 * num.height / sp[0].height
        ang = float(rng.uniform(0, 360))
        ox, oy = splash_centre(sp[13], ang)            # put the splash's own middle (not its picture's) under the number
        place(fg, sp[k], nx - ox * sc, cy + num.height * 0.04 - oy * sc, sc, ang=ang, alpha=1 - exit_k)
    # the shock ring
    if NUM_HIT <= t < NUM_HIT + 10:
        q = (t - NUM_HIT) / 10
        r = H * (0.12 + 0.85 * ease_out(q))
        ring = Image.new('RGBA', (W, H))
        ImageDraw.Draw(ring).ellipse([nx - r, cy - r, nx + r, cy + r], outline=(255, 240, 220, int(170 * (1 - q))),
                                     width=max(2, int(H * 0.022 * (1 - q) + 2)))
        fg.alpha_composite(ring.filter(ImageFilter.GaussianBlur(1.2)))
    # FLOOR slams in
    if t >= 4:
        q = (t - 4) / (FLOOR_HIT - 4)
        sc = 2.4 - 1.4 * back_out(q) if q < 1 else 1.0
        place(fg, word, wx, cy, sc * grow, ang=-6 * (1 - ease_out(q)), alpha=min(1.0, (t - 3) / 3) * text_alpha)
    # the shine across FLOOR
    if 24 <= t < 35:
        q = (t - 24) / 10
        m = np.asarray(wmask).astype(np.float32) / 255
        hh, ww = m.shape
        yy, xx = np.mgrid[0:hh, 0:ww].astype(np.float32)
        xc = -0.3 * ww + 1.6 * ww * q
        band = np.clip(1 - np.abs((xx - xc) + 0.45 * (yy - hh / 2)) / (0.12 * ww), 0, 1)
        a = (band * m * 0.6 * 255 * text_alpha).astype(np.uint8)
        shine = Image.new('RGBA', (ww, hh), (255, 255, 255, 0))
        shine.putalpha(Image.fromarray(a, 'L'))
        place(fg, shine, wx, cy, grow)
    # the number slams in, then breathes
    if t >= 10:
        q = (t - 10) / (NUM_HIT - 10)
        sc = 3.0 - 2.0 * back_out(q) if q < 1 else 1 + 0.035 * np.sin((t - NUM_HIT) * 0.42)
        place(fg, num, nx, cy, sc * grow, ang=12 * (1 - ease_out(q)), alpha=min(1.0, (t - 9) / 3) * text_alpha)
    # star sparks: a burst at the number's impact, then sparkles twinkling around the text
    sparks = [strip(A + f'shoot/fx/hit_spark_{i}.png', 5) for i in range(4)]
    for j in range(7):
        t0 = NUM_HIT + j % 3
        if t0 <= t < t0 + 5:
            ang = 2 * np.pi * j / 7 + rng.uniform(-0.3, 0.3)
            rad = num.height * rng.uniform(0.75, 1.1) * (1 + 0.5 * (t - t0) / 5)
            place(fg, sparks[j % 4][t - t0], nx + np.cos(ang) * rad, cy + np.sin(ang) * rad * 0.8,
                  0.55 * num.height / 85)
        else:
            rng.uniform(-0.3, 0.3), rng.uniform(0.75, 1.1)
    tw = np.random.default_rng(seed + 7)
    for j in range(12):
        t0 = 18 + j * 2.5
        px = W / 2 + tw.uniform(-0.55, 0.55) * total
        py = cy + tw.uniform(-0.75, 0.75) * num.height
        k = int(t - t0)
        if 0 <= k < 5 and t < 48:
            place(fg, sparks[j % 4][k], px, py, 0.22 * num.height / 85)
    # dust motes floating up in the dark
    if 6 <= t < 56:
        mote = Image.open(MOTE).convert('RGBA') if 'mote' not in _C else _C['mote']
        _C['mote'] = mote
        mr = np.random.default_rng(seed + 11)
        for j in range(16):
            x0, y0, sp_ = mr.uniform(0.05, 0.95) * W, mr.uniform(0.35, 1.05) * H, mr.uniform(0.0025, 0.006) * H
            tw_ph = mr.uniform(0, 2 * np.pi)
            a = (0.35 + 0.35 * np.sin(t * 0.35 + tw_ph)) * black
            place(fg, mote, x0 + 6 * np.sin(t * 0.1 + tw_ph), y0 - sp_ * (t - 6), H / 540 * 1.6, alpha=a)
    # white flashes on the impacts
    for hit, amp in ((FLOOR_HIT, 0.28), (NUM_HIT, 0.4)):
        k = t - hit
        if 0 <= k < 4:
            out.alpha_composite(Image.new('RGBA', (W, H), (255, 255, 255, int(255 * amp * (1 - k / 4)))))
    fg_alpha = black if t >= 52 else 1.0
    if fg_alpha < 0.999:
        a = np.asarray(fg).copy()
        a[..., 3] = (a[..., 3] * fg_alpha).astype(np.uint8)
        fg = Image.fromarray(a, 'RGBA')
    out.alpha_composite(fg)
    return out.convert('RGB')


if __name__ == '__main__':
    import sys
    sys.path.insert(0, '/home/claude/scripts')
    import kitchen_anim as KA
    base = KA.frame(3.0).convert('RGB').resize((960, 536), Image.LANCZOS)
    shots = [apply(base, t, 2) for t in (3, 6, 10, 15, 22, 30, 50, 56)]
    sheet = Image.new('RGB', (960 * 2 + 6, 536 * 4 + 18), (0, 0, 0))
    for i, s in enumerate(shots):
        sheet.paste(s, ((i % 2) * 966, (i // 2) * 542))
    sheet.resize((sheet.width // 2, sheet.height // 2), Image.LANCZOS).save('/tmp/floor_up_sheet.png')
    print('ok')
