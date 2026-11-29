"""The stage HUD at the top of the battle screen: one slim, short straight line (Artem's pick, Gemini art).

  Kitchen 1-8  o-o-o-o-o-o-o-O-o-o flag

The map's name and floor-wave sit on the left (text in code, Lilita One: the name in warm yellow, floor-wave in white,
both with the game's dark outline). Then a short thin bar with 10 small wave dots: cleared waves are red, the current
wave is a bigger glowing dot that gently pulses, the rest are empty, and the bar fills red up to where you are. A small
flag ends the line. Clearing a wave: that dot fills with a pop and a sparkle, the red runs on to the next dot and it
starts to glow. Clearing wave 10: the last dot fills, the red runs to the flag and the flag flaps, then the dots empty
again from left to right and the floor number goes up. 10 waves per floor; floors never end. Used on every map.

Art (squished_assets/ui/stage_banner/gemini/line): node_filled, node_current (with its glow), node_empty, bar, flag.
python3 stage_hud.py   writes stage_line_states.png"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

L = '/home/claude/squished_assets/ui/stage_banner/gemini/line/'
FONT = '/home/claude/squished_assets/ui/stage_banner/fonts/lilita-one-latin-400-normal.woff'
SPARK = '/home/claude/squished_assets/anim_export/shoot/fx/hit_spark_{}.png'
OUT = '/home/claude/squished_assets/ui/stage_banner/'
WAVES_PER_FLOOR = 10
INK = (26, 26, 26, 255)                    # the game's outline colour #1A1A1A
NAME_RGB = (255, 212, 94, 255)
NUM_RGB = (255, 255, 255, 255)
RED = np.array([214.0, 83.0, 89.0])        # the filled dot's red, for the bar's fill
# layout in "art pixels"; draw() scales it so the text is TEXT_ON_SCREEN of the screen width tall
FONT_PX = 66
TEXT_ON_SCREEN = 0.032                     # font size as a share of the screen width (about 35 px on a 1080 phone)
GAP_TEXT = 26                              # text -> first dot
D = 44                                     # dot to dot (was 84: Artem found the line too long)
NODE_SCALE = 0.70                          # small dots: the filled ball is about 37 art px
CUR_SCALE = 0.55                           # the current dot's ball is about 1.5x a filled one
BAR_H = 22
FLAG_H = 46
H = 110
_A = {}


def floor_wave(start_floor, start_wave, waves_done):
    """where you are after clearing some waves"""
    n = (start_floor - 1) * WAVES_PER_FLOOR + (start_wave - 1) + waves_done
    return n // WAVES_PER_FLOOR + 1, n % WAVES_PER_FLOOR + 1


def font(size):
    f = _A.setdefault('font', {})
    if size not in f:
        f[size] = ImageFont.truetype(FONT, size)
    return f[size]


def piece(name):
    if name not in _A:
        _A[name] = Image.open(L + name + '.png').convert('RGBA')
    return _A[name]


def bar_filled():
    """the bar with its cream inside turned juice red (same outline, same shading)"""
    if 'bar_filled' not in _A:
        a = np.asarray(piece('bar')).astype(np.float32)
        mn = a[..., :3].min(-1)
        w = np.clip((mn - 120) / 120.0, 0, 1)[..., None]
        shade = 0.86 + 0.14 * (a[..., :3].mean(-1, keepdims=True) / 255.0)
        a[..., :3] = a[..., :3] * (1 - w) + RED * shade * w
        _A['bar_filled'] = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')
    return _A['bar_filled']


def three_slice(img, w, h, cap=16):
    k = h / img.height
    cw = max(1, int(round(cap * k)))
    out = Image.new('RGBA', (w, h))
    out.alpha_composite(img.crop((0, 0, cap, img.height)).resize((cw, h), Image.LANCZOS), (0, 0))
    out.alpha_composite(img.crop((cap, 0, img.width - cap, img.height)).resize((max(1, w - 2 * cw), h), Image.LANCZOS),
                        (cw, 0))
    out.alpha_composite(img.crop((img.width - cap, 0, img.width, img.height)).resize((cw, h), Image.LANCZOS), (w - cw, 0))
    return out


def sparks():
    if 'sparks' not in _A:
        out = []
        for k in range(2):
            s = Image.open(SPARK.format(k)).convert('RGBA')
            fw = s.width // 5
            out.append([s.crop((i * fw, 0, (i + 1) * fw, s.height)) for i in range(5)])
        _A['sparks'] = out
    return _A['sparks']


def put(dst, img, cx, cy, scale=1.0, alpha=1.0):
    if scale <= 0.01 or alpha <= 0.01:
        return
    key = (id(img), round(scale, 3))
    cache = _A.setdefault('scaled', {})
    if key not in cache:
        if len(cache) > 400:
            cache.clear()
        cache[key] = img.resize((max(1, int(round(img.width * scale))), max(1, int(round(img.height * scale)))),
                                Image.LANCZOS) if scale != 1.0 else img
    img = cache[key]
    if alpha < 0.999:
        a = np.asarray(img).copy()
        a[..., 3] = (a[..., 3] * alpha).astype(np.uint8)
        img = Image.fromarray(a, 'RGBA')
    dst.alpha_composite(img, (int(round(cx - img.width / 2)), int(round(cy - img.height / 2))))


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 2


class LineHUD:
    """call set(floor, wave, frame) every frame with where you are, then draw(picture, frame)"""

    def __init__(self, name, floor, wave):
        self.name, self.floor, self.wave = name, floor, wave
        self.event = None                      # ('wave', t0, old_wave) or ('floor', t0)
        self.pop_at = -99
        self._layout()

    def _layout(self):
        """room for the text is kept for the widest wave ("-10"), so the line never moves when the numbers change"""
        d = ImageDraw.Draw(Image.new('RGBA', (8, 8)))
        self.text_w = d.textlength(f'{self.name} {"9" * len(str(self.floor))}-10', font=font(FONT_PX)) + 24
        self.cx = [self.text_w + GAP_TEXT + 26 + i * D for i in range(WAVES_PER_FLOOR)]
        self.flag_x = self.cx[-1] + 46
        self.bar_x0, self.bar_x1 = self.cx[0] - 16, self.flag_x + 12
        self.W = int(self.bar_x1 + 22)
        self.cy = H / 2 + 4

    def set(self, floor, wave, f):
        if (floor, wave) == (self.floor, self.wave):
            return
        if floor > self.floor:
            self.event = ('floor', f)
        else:
            self.event = ('wave', f, self.wave)
        grew = len(str(floor)) != len(str(self.floor))
        self.floor, self.wave, self.pop_at = floor, wave, f
        if grew:
            self._layout()

    def _state(self, f):
        """every dot's look (kind, scale, sparkle frame), where the red runs (from, to), the flag's flap"""
        n = WAVES_PER_FLOOR
        cur = self.wave - 1
        dots = [('filled', 1.0, None) if i < cur else ('current', 1.0, None) if i == cur else ('empty', 1.0, None)
                for i in range(n)]
        red, flap = (self.bar_x0, self.cx[cur]), 0.0
        if self.event is not None:
            kind, t0 = self.event[0], self.event[1]
            t = f - t0
            if kind == 'wave' and t < 12:
                old = self.event[2] - 1
                dots[old] = ('filled', 1 + 0.4 * (1 - ease(t / 6)), t if t < 5 else None)
                red = (self.bar_x0, self.cx[old] + (self.cx[cur] - self.cx[old]) * ease(t / 7))
                dots[cur] = ('empty', 1.0, None) if t < 4 else ('current', 0.6 + 0.4 * ease((t - 4) / 6), None)
            elif kind == 'floor' and t < 36:
                if t < 6:                                       # the last dot fills, the red runs to the flag
                    dots = [('filled', 1.0, None)] * (n - 1) + [('filled', 1 + 0.4 * (1 - ease(t / 6)), t if t < 5 else None)]
                    red = (self.bar_x0, self.cx[-1] + (self.flag_x - self.cx[-1]) * ease(t / 6))
                elif t < 18:                                    # the flag flaps
                    dots = [('filled', 1.0, None)] * n
                    red = (self.bar_x0, self.flag_x)
                    flap = np.sin((t - 6) * 1.1) * (1 - (t - 6) / 12)
                else:                                           # the dots empty from left to right, then dot 1 glows
                    k = t - 18
                    dots = [('filled', 1.0, None) if k < i else ('empty', 0.7 + 0.3 * ease((k - i) / 3), None)
                            for i in range(n)]
                    edge = min(n - 1, int(k))
                    red = (self.cx[edge] if k < n else self.flag_x, self.flag_x)
                    if k >= n + 1:
                        red = (self.bar_x0, self.cx[0])
                        dots[0] = ('current', 0.6 + 0.4 * ease((k - n - 1) / 5), None)
            else:
                self.event = None
        return dots, red, flap

    def frame(self, f):
        im = Image.new('RGBA', (self.W, H))
        dots, red, flap = self._state(f)
        cy = self.cy
        # the bar, then its red fill
        bar_w = int(self.bar_x1 - self.bar_x0)
        if _A.get('bar_img', (None,))[0] != bar_w:
            _A['bar_img'] = (bar_w, three_slice(piece('bar'), bar_w, BAR_H), three_slice(bar_filled(), bar_w, BAR_H))
        _, b_empty, b_full = _A['bar_img']
        by = int(round(cy - BAR_H / 2))
        im.alpha_composite(b_empty, (int(self.bar_x0), by))
        a, b = int(round(red[0] - self.bar_x0)), int(round(red[1] - self.bar_x0))
        if b - a > 4:
            im.alpha_composite(b_full.crop((a, 0, b, BAR_H)), (int(self.bar_x0) + a, by))
        # the flag at the end of the line
        fl = piece('flag')
        fk = FLAG_H / fl.height
        fl_s = fl.resize((max(1, int(fl.width * fk * (1 + 0.25 * flap))), FLAG_H), Image.LANCZOS)
        im.alpha_composite(fl_s, (int(self.flag_x - 3 * fk), int(cy + 6 - fl_s.height)))
        # the dots
        pulse = 1 + 0.06 * np.sin(2 * np.pi * f / 22)
        for i, (kind, sc, sp) in enumerate(dots):
            x = self.cx[i]
            if kind == 'filled':
                put(im, piece('node_filled'), x, cy, NODE_SCALE * sc)
            elif kind == 'empty':
                put(im, piece('node_empty'), x, cy, NODE_SCALE * sc)
            else:
                glow = 0.75 + 0.25 * np.sin(2 * np.pi * f / 22)
                put(im, piece('node_current'), x, cy, CUR_SCALE * sc * pulse, alpha=min(1.0, sc) * glow ** 0.3)
            if sp is not None:                                  # a little burst when the dot fills
                put(im, sparks()[i % 2][sp], x, cy - 3, 0.7)
        # the text, right-aligned against the line
        d = ImageDraw.Draw(im)
        pop = max(0.0, 1 - (f - self.pop_at) / 8)
        f0 = font(FONT_PX)
        nums = f'{self.floor}-{self.wave}'
        sc = 1 + 0.3 * pop
        fn = font(int(FONT_PX * sc))
        num_w = d.textlength(nums, font=f0)
        name_w = d.textlength(self.name, font=f0)
        right = self.cx[0] - 26 - GAP_TEXT
        ty = cy - FONT_PX * 0.62
        d.text((right - num_w - 22 - name_w, ty), self.name, font=f0, fill=NAME_RGB, stroke_width=6, stroke_fill=INK)
        nw = d.textlength(nums, font=fn)
        d.text((right - num_w + (num_w - nw) / 2, ty - (sc - 1) * FONT_PX * 0.62), nums, font=fn, fill=NUM_RGB,
               stroke_width=int(round(6 * sc)), stroke_fill=INK)
        return im

    def draw(self, frame, f, top_frac=0.014):
        """the line at the top centre of a picture, sized to the picture's width"""
        b = self.frame(f)
        k = TEXT_ON_SCREEN * frame.width / FONT_PX
        b = b.resize((max(1, int(round(b.width * k))), max(1, int(round(b.height * k)))), Image.LANCZOS)
        x, y = (frame.width - b.width) // 2, int(frame.height * top_frac)
        # a soft shadow under the line, so it reads on light and busy backgrounds
        a = b.getchannel('A').filter(ImageFilter.GaussianBlur(3))
        sh = Image.new('RGBA', b.size, (40, 25, 15, 0))
        sh.putalpha(a.point(lambda v: int(v * 0.42)))
        for layer, dy in ((sh, 2), (b, 0)):
            if frame.mode == 'RGBA':
                frame.alpha_composite(layer, (x, y + dy))
            else:
                frame.paste(layer, (x, y + dy), layer)
        return frame


def states_picture(path):
    hud = LineHUD('Kitchen', 1, 1)
    seq = {0: (1, 1), 10: (1, 8), 40: (1, 9), 70: (1, 10), 100: (2, 1)}
    shots = {}
    for f in range(150):
        if f in seq:
            hud.set(*seq[f], f)
        if f in (5, 30, 43, 104, 112, 140):
            shots[f] = hud.frame(f)
    W, Hh = shots[5].size
    board = Image.new('RGB', (W + 40, (Hh + 8) * len(shots) + 16), (216, 184, 144))
    for i, f in enumerate(sorted(shots)):
        board.paste(shots[f], (20, 8 + i * (Hh + 8)), shots[f])
    board.save(path)
    return W


if __name__ == '__main__':
    w = states_picture(OUT + 'stage_line_states.png')
    print('ok, art width', w, '-> on a 960 px screen', round(w * TEXT_ON_SCREEN * 960 / FONT_PX), 'px')
