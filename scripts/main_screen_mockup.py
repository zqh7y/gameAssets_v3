"""The main game screen, put together from the approved art: a picture of how the game should look on a phone, and the
layout numbers for Claude Code (ui/main_screen/layout.json). Portrait 1080 x 1920, like Legend of Slime. v2 (Artem's
changes, Nov 29): no tab bar, a wide fight strip showing the whole kitchen (the cherry and the enemies are twice as far
apart), the skill buttons on their own one-colour band, only money (with its per-second income) and gems on top,
no quest note, and new cartoon upgrade icons with no circle behind them. Later the same day: the DPS box between the
money and the gems (Artem picked the place), and no AUTO button.

  y    0-558   the fight: the whole kitchen (scaled 0.785), cut just under the counter top where everyone stands
  y  558-698   the skill band: one colour, 6 skill slots (the AUTO button was deleted: Artem, "its useless")
  y  688-1920  the upgrades: the wooden board with 6 upgrade cards

All text is drawn in code with Lilita One, never in the art. python3 main_screen_mockup.py writes
squished_assets/ui/main_screen/main_screen_mockup.png and layout.json."""
import json
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, '/home/claude/scripts')
import kitchen_anim as KA
import enemies_kitchen as EK
import shoot_preview as SP
import rig_fruit_shoot as SH
import stage_hud as HUD

M = '/home/claude/squished_assets/ui/main_screen/'
FONT = '/home/claude/squished_assets/ui/stage_banner/fonts/lilita-one-latin-400-normal.woff'
W, H = 1080, 1920
KS = W / KA.W                               # the whole kitchen across the screen: 0.785
GROUND = KA.lay['ground_y'] * KS            # 524: everyone stands here
FIGHT_H = int(round(GROUND + 34))           # the fight ends just under the counter top (the "green line")
BAND_H = 140
BAND_RGB = (122, 78, 44, 255)               # the skill band: one warm wood-brown colour
BOARD_Y = FIGHT_H + BAND_H - 6
BOARD_M, BOARD_K = 100, 0.85                   # the board's 9-slice: 100 px corners in the art, drawn at 0.85
CARD_H, CARD_X, CARD_PAD = 168, 66, 66        # 6 cards spread evenly inside the board's rim
INK = (26, 26, 26, 255)
WHITE = (255, 255, 255, 255)
BROWN = (122, 74, 42, 255)                  # labels on cream
DARK_BROWN = (74, 46, 26, 255)              # values on cream
RATE = (255, 230, 160, 255)                 # the coins-per-second text (and the DPS box's words)
LOW = (255, 107, 94, 255)                   # the DPS number while it is below what the wave needs
LAYOUT = {}


def font(px):
    return ImageFont.truetype(FONT, int(px))


def art(path):
    return Image.open(M + path).convert('RGBA')


def scale_to(img, w=None, h=None):
    if w is None:
        w = img.width * h / img.height
    if h is None:
        h = img.height * w / img.width
    return img.resize((max(1, int(round(w))), max(1, int(round(h)))), Image.LANCZOS)


def fit(img, box_w, box_h):
    k = min(box_w / img.width, box_h / img.height)
    return scale_to(img, w=img.width * k)


def three_slice(img, w, h, left, right):
    """scale the art to height h, then stretch only its middle to width w (the ends keep their shape)"""
    k = h / img.height
    src = scale_to(img, h=h)
    l, r = int(round(left * k)), int(round(right * k))
    out = Image.new('RGBA', (int(w), int(h)))
    out.alpha_composite(src.crop((0, 0, l, src.height)), (0, 0))
    mid = src.crop((l, 0, src.width - r, src.height)).resize((max(1, int(w) - l - r), src.height), Image.LANCZOS)
    out.alpha_composite(mid, (l, 0))
    out.alpha_composite(src.crop((src.width - r, 0, src.width, src.height)), (int(w) - r, 0))
    return out


def nine_slice(img, w, h, m, k=1.0):
    """9-slice: the corners keep their shape (scaled by k), the edges and the middle stretch"""
    w, h = int(w), int(h)
    sm = int(round(m * k))
    out = Image.new('RGBA', (w, h))
    xs_src, ys_src = [0, m, img.width - m, img.width], [0, m, img.height - m, img.height]
    xs_dst, ys_dst = [0, sm, w - sm, w], [0, sm, h - sm, h]
    for i in range(3):
        for j in range(3):
            dw, dh = xs_dst[i + 1] - xs_dst[i], ys_dst[j + 1] - ys_dst[j]
            if dw > 0 and dh > 0:
                tile = img.crop((xs_src[i], ys_src[j], xs_src[i + 1], ys_src[j + 1])).resize((dw, dh), Image.LANCZOS)
                out.alpha_composite(tile, (xs_dst[i], ys_dst[j]))
    return out


def text(d, xy, s, px, fill, stroke=0, anchor='la'):
    d.text(xy, s, font=font(px), fill=fill, stroke_width=stroke, stroke_fill=INK, anchor=anchor)


def place(dst, img, x, y, name=None):
    dst.alpha_composite(img, (int(round(x)), int(round(y))))
    if name:
        LAYOUT[name] = [int(round(x)), int(round(y)), img.width, img.height]


def fight():
    """the whole kitchen across the screen, cut just under the counter top; the cherry on the left firing, the
    enemies far off on the right"""
    room = KA.frame(2.0)                                     # 1376 x 768, the props moving
    sc = Image.new('RGBA', (EK.SW, EK.SHH))
    G = EK.GROUND
    for kind_, v, x, ang in (('ant', 2, 980, 30), ('fast', 5, 1760, 200)):
        EK.draw_flat_splash(sc, dict(kind=kind_, v=v, x=x, ang=ang, sc=EK.KINDS[kind_]['sc'], t0=0), 13)
    C = SH.setup('cherry', 'ak47')
    states, events = SH.cycle(C)
    frames, meta = SH.render_cycle(C, states)
    _, idle = SH.frame(C, {})
    shot = [ev['frame'] for ev in events if ev.get('shot')][0]
    off = np.array([330 - idle['body_c'][0], G - idle['ground']])
    fx = SH.EXPORT + '/fx/'
    shell = Image.open(fx + 'ak47_shell.png').convert('RGBA')
    for x, ang in ((300, 20), (360, 170), (420, 95)):
        SP.put(sc, shell, x, G + 6, ang, 1.0)
    sc.alpha_composite(frames[shot], (int(off[0]), int(off[1])))
    mz = np.array(meta[shot]['muzzle']) + off
    bullet = Image.open(fx + 'ak47_bullet.png').convert('RGBA')
    for x in (mz[0] + 260, mz[0] + 520):
        SP.put(sc, bullet, x, mz[1] + 2, 0, 1.0, anchor=(1.0, 0.5))
    for name, x, fi in (('ant', 1180, 1), ('fire_ant', 1420, 5), ('fast', 1640, 2), ('ant', 1990, 3)):
        k = EK.kind(name)
        sc.alpha_composite(k['frames'][fi], (int(x - k['w'] / 2), int(G - k['feet'])))
    k = EK.kind('ant')
    SP.put(sc, SP.load_strip(fx + 'hit_spark_1.png', 5)[1], 1180 - k['w'] / 2 + k['left'] + 16, G - 60, 0, 1.0)
    SP.put(sc, EK.kind('butterfly_ant')['frames'][2], 1250, G - 640, -4, 1.0)   # Nov 30: the butterfly ant
    fr = sc.resize((KA.W, KA.H), Image.LANCZOS)
    room.alpha_composite(fr.crop((0, -EK.DY, KA.W, KA.H)), (0, 0))
    big = room.resize((W, int(round(KA.H * KS))), Image.LANCZOS)
    LAYOUT['fight'] = dict(rect=[0, 0, W, FIGHT_H], kitchen_scale=round(KS, 4), kitchen_crop='whole width, cut at the bottom',
                           ground_y=int(round(GROUND)), cherry_x=int(round(330 * EK.SC * KS)))
    return big.crop((0, 0, W, FIGHT_H))


def top_bar(screen):
    d = ImageDraw.Draw(screen)
    pill = art('panels/pill_dark.png')
    y, ph = 20, 60
    # money, with how much it earns per second
    x, w = 20, 380
    place(screen, three_slice(pill, w, ph, 55, 55), x, y, 'top_money_pill')
    coin = scale_to(art('icons/seed.png'), h=80)
    place(screen, coin, x - 10, y + ph / 2 - 40, 'top_money_icon')
    f1, f2 = font(34), font(26)
    v, r = '973', ' - 12/sec'
    tw = d.textlength(v, font=f1) + d.textlength(r, font=f2)
    tx = x + coin.width - 6 + (w - coin.width + 6 - tw) / 2
    text(d, (tx, y + ph / 2 + 2), v, 34, WHITE, 4, 'lm')
    text(d, (tx + d.textlength(v, font=f1), y + ph / 2 + 4), r, 26, RATE, 4, 'lm')
    # gems (sugar cubes)
    w2 = 230
    x2 = W - 20 - w2
    place(screen, three_slice(pill, w2, ph, 55, 55), x2, y, 'top_gems_pill')
    cube = scale_to(art('icons/sugar_cube.png'), h=80)
    place(screen, cube, x2 - 14, y + ph / 2 - 40, 'top_gems_icon')
    text(d, (x2 + cube.width - 14 + (w2 - cube.width + 14) / 2, y + ph / 2 + 2), '120', 34, WHITE, 4, 'mm')
    # between them the DPS box: the cherry's DPS / the DPS this wave needs (the first number is red while it's below)
    dw = 300
    dx = (x + w + x2) / 2 - dw / 2
    place(screen, three_slice(pill, dw, ph, 55, 55), dx, y, 'top_dps_pill')
    parts = (('DPS ', 26, RATE, 4), ('62', 34, LOW, 2), (' / 85', 26, RATE, 4))
    tx = dx + (dw - sum(d.textlength(t, font=font(px)) for t, px, _, _ in parts)) / 2
    for t, px, fill, dy in parts:
        text(d, (tx, y + ph / 2 + dy), t, px, fill, 4, 'lm')
        tx += d.textlength(t, font=font(px))


def skill_band(screen):
    d = ImageDraw.Draw(screen)
    band = Image.new('RGBA', (W, BAND_H), BAND_RGB)
    bd = ImageDraw.Draw(band)
    bd.rectangle([0, 0, W, 4], fill=INK)                                  # the game's dark outline on top
    bd.rectangle([0, 5, W, 8], fill=(150, 102, 62, 255))                  # a little light along the top edge
    place(screen, band, 0, FIGHT_H, 'skill_band')
    s, gap, x = 100, 12, 24
    y = FIGHT_H + (BAND_H - s) / 2 - 4
    for i in range(6):
        img = art('buttons/skill_slot_add.png' if i == 0 else 'buttons/skill_slot_locked.png')
        place(screen, scale_to(img, w=s), x + i * (s + gap), y, f'skill_slot_{i + 1}')


def upgrades(screen):
    d = ImageDraw.Draw(screen)
    board = nine_slice(art('panels/bottom_panel_board.png'), W, H - BOARD_Y, BOARD_M, BOARD_K)
    place(screen, board, 0, BOARD_Y, 'upgrade_board')
    rows = [('stat_damage', 'Damage', '450', 44, '99', True), ('stat_hp', 'Health', '240', 14, '26', True),
            ('stat_hp_regen', 'Health Regen', '0.7%/s', 0, '10', True),
            ('stat_fire_rate', 'Fire Rate', '1.2/s', 3, '1.2K', False),
            ('stat_crit_chance', 'Crit Chance', '5%', 0, '40', True),
            ('stat_crit_damage', 'Crit Damage', '150%', 0, '60', True)]
    card_art = art('panels/upgrade_card.png')
    y0 = BOARD_Y + CARD_PAD
    gap = (H - CARD_PAD - y0 - len(rows) * CARD_H) / (len(rows) - 1)
    LAYOUT['upgrade_cards'] = dict(first_y=y0, height=CARD_H, gap=round(gap, 1), x=CARD_X, width=W - 2 * CARD_X)
    for i, (icon, name, val, lv, cost, can) in enumerate(rows):
        y = int(round(y0 + i * (CARD_H + gap)))
        card = three_slice(card_art, W - 2 * CARD_X, CARD_H, 70, 70)
        place(screen, card, CARD_X, y, f'upgrade_card_{i + 1}')
        cx, cy = CARD_X + 92, y + 0.42 * CARD_H
        ic = fit(art(f'icons/{icon}.png'), 124, 104)
        place(screen, ic, cx - ic.width / 2, cy - ic.height / 2, f'upgrade_card_{i + 1}_icon')
        text(d, (cx, y + 0.76 * CARD_H), f'Lv {lv}', 28, WHITE, 4, 'mm')
        tx = CARD_X + 186
        d.line([(tx - 18, y + 0.18 * CARD_H), (tx - 18, y + 0.74 * CARD_H)], fill=(222, 200, 162, 255), width=5)
        text(d, (tx, y + 0.33 * CARD_H), name, 34, BROWN, 0, 'lm')
        text(d, (tx, y + 0.61 * CARD_H), val, 50, DARK_BROWN, 0, 'lm')
        btn = three_slice(art('buttons/button_green.png' if can else 'buttons/button_grey.png'), 252, 118, 60, 60)
        bx, by = W - CARD_X - 26 - btn.width, y + 0.48 * CARD_H - btn.height / 2
        place(screen, btn, bx, by, f'upgrade_card_{i + 1}_button')
        text(d, (bx + btn.width / 2, by + 0.28 * btn.height), 'Upgrade', 33, WHITE, 4, 'mm')      # on the green face
        coin = scale_to(art('icons/seed.png'), h=44)      # the seed is tall and thin, so a little bigger
        cw = d.textlength(cost, font=font(33))
        sx = bx + btn.width / 2 - (coin.width + 8 + cw) / 2
        place(screen, coin, sx, by + 0.585 * btn.height - coin.height / 2)
        text(d, (sx + coin.width + 8, by + 0.585 * btn.height + 2), cost, 33, WHITE if can else (235, 235, 235, 255), 4, 'lm')


def main():
    screen = Image.new('RGBA', (W, H), BAND_RGB)
    screen.alpha_composite(fight(), (0, 0))
    hud = HUD.LineHUD('Kitchen', 1, 8)
    line_layer = Image.new('RGBA', (W, H))
    hud.draw(line_layer, 6, top_frac=96 / H)
    screen.alpha_composite(line_layer)
    a = np.asarray(line_layer)[..., 3] > 0
    ys, xs = np.nonzero(a)
    LAYOUT['stage_line'] = [int(xs.min()), int(ys.min()), int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)]
    top_bar(screen)
    upgrades(screen)
    skill_band(screen)
    out = screen.convert('RGB')
    out.save(M + 'main_screen_mockup.png')
    f = W / EK.SW                                   # scene px -> screen px; the cherry's art is at scene scale
    LAYOUT['units_on_screen'] = dict(note='multiply the art (every strip of the unit) by this', cherry=round(f, 4),
                                     small_ant=round(f * EK.KINDS['ant']['sc'], 4),
                                     fast_ant=round(f * EK.KINDS['fast']['sc'], 4),
                                     fire_ant=round(f * EK.KINDS['fire_ant']['sc'], 4),
                                     wasp_ant=round(f * EK.KINDS['wasp_ant']['sc'], 4),
                                     butterfly_ant=round(f * EK.KINDS['butterfly_ant']['sc'], 4),
                                     bosses='squished_assets/anim_export/bosses/bosses.json: on_screen of each boss')
    json.dump(dict(screen=[W, H], note='x, y, width, height in px on a 1080 x 1920 portrait screen', **LAYOUT),
              open(M + 'layout.json', 'w'), indent=1)
    return out


if __name__ == '__main__':
    main()
    print('ok', 'fight height', FIGHT_H, 'ground', round(GROUND), 'board from', BOARD_Y)
