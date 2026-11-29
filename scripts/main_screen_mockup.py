"""The main game screen, put together from the approved art: a picture of how the game should look on a phone, and the
layout numbers for Claude Code (ui/main_screen/layout.json). Portrait 1080 x 1920, like Legend of Slime:

  top (y 0-1000)     the kitchen fight: the cherry on the left shoots the enemies coming from the right; over it the
                     top bar (power, coins, sugar cubes, menu), the stage line, the quest note, the side tab, and the
                     row of skill slots with the AUTO button
  bottom (1000-1920) the upgrades: a wooden board with upgrade cards (icon, level, name, value, green Upgrade button
                     with the price in coins; grey when you can't pay), and the tab bar with 6 tabs

All text is drawn in code with Lilita One, never in the art. python3 main_screen_mockup.py writes
squished_assets/ui/main_screen/main_screen_mockup.png and layout.json."""
import json
import os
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
BATTLE_H = 1000                             # the fight fills the top 1000 px
INK = (26, 26, 26, 255)
WHITE = (255, 255, 255, 255)
BROWN = (122, 74, 42, 255)                  # labels on cream
DARK_BROWN = (74, 46, 26, 255)              # values on cream
YELLOW = (255, 212, 94, 255)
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


def three_slice(img, w, h, left, right):
    """scale the art to height h, then stretch only its middle to width w (ends keep their shape)"""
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
    """9-slice: corners keep their shape (scaled by k), edges and middle stretch"""
    w, h = int(w), int(h)
    sm = int(round(m * k))
    out = Image.new('RGBA', (w, h))
    xs_src = [0, m, img.width - m, img.width]
    ys_src = [0, m, img.height - m, img.height]
    xs_dst = [0, sm, w - sm, w]
    ys_dst = [0, sm, h - sm, h]
    for i in range(3):
        for j in range(3):
            box = (xs_src[i], ys_src[j], xs_src[i + 1], ys_src[j + 1])
            dw, dh = xs_dst[i + 1] - xs_dst[i], ys_dst[j + 1] - ys_dst[j]
            if dw > 0 and dh > 0:
                out.alpha_composite(img.crop(box).resize((dw, dh), Image.LANCZOS), (xs_dst[i], ys_dst[j]))
    return out


def text(d, xy, s, px, fill, stroke=0, anchor='la'):
    d.text(xy, s, font=font(px), fill=fill, stroke_width=stroke, stroke_fill=INK, anchor=anchor)


def place(dst, img, x, y, name=None):
    dst.alpha_composite(img, (int(round(x)), int(round(y))))
    if name:
        LAYOUT[name] = [int(round(x)), int(round(y)), img.width, img.height]


def battle():
    """the kitchen fight in the top 1000 px (the kitchen scaled to fill the height, its left side shown)"""
    room = KA.frame(2.0)                                     # 1376 x 768, the props moving
    sc_layer = Image.new('RGBA', (EK.SW, EK.SHH))
    G = EK.GROUND
    # floor marks from earlier kills
    for kind_, v, x, ang in (('ant', 2, 640, 30), ('fast', 5, 1180, 200)):
        EK.draw_flat_splash(sc_layer, dict(kind=kind_, v=v, x=x, ang=ang, sc=EK.KINDS[kind_]['sc'], t0=0), 13)
    # the cherry, firing
    C = SH.setup('cherry', 'ak47')
    states, events = SH.cycle(C)
    frames, meta = SH.render_cycle(C, states)
    _, idle = SH.frame(C, {})
    shot = [ev['frame'] for ev in events if ev.get('shot')][0]
    off = np.array([330 - idle['body_c'][0], G - idle['ground']])
    fx = SH.EXPORT + '/fx/'
    shell = Image.open(fx + 'ak47_shell.png').convert('RGBA')
    for x, ang in ((300, 20), (360, 170), (420, 95)):
        SP.put(sc_layer, shell, x, G + 6, ang, 1.0)
    sc_layer.alpha_composite(frames[shot], (int(off[0]), int(off[1])))
    mz = np.array(meta[shot]['muzzle']) + off
    bullet = Image.open(fx + 'ak47_bullet.png').convert('RGBA')
    for x in (mz[0] + 170, mz[0] + 330):
        SP.put(sc_layer, bullet, x, mz[1] + 2, 0, 1.0, anchor=(1.0, 0.5))
    # the enemies (facing left), the first one taking a hit
    for name, x, fi in (('ant', 800, 1), ('ant', 1000, 5), ('mouse', 1250, 3)):
        k = EK.kind(name)
        im = k['frames'][fi]
        sc_layer.alpha_composite(im, (int(x - k['w'] / 2), int(G - k['feet'])))
    spark = SP.load_strip(fx + 'hit_spark_1.png', 5)[1]
    k = EK.kind('ant')
    SP.put(sc_layer, spark, 800 - k['w'] / 2 + k['left'] + 16, G - 60, 0, 1.0)
    bk = EK.kind('butterfly')
    SP.put(sc_layer, bk['frames'][2], 960, G - 400, -4, 1.0)
    fr = sc_layer.resize((KA.W, KA.H), Image.LANCZOS)
    room.alpha_composite(fr.crop((0, -EK.DY, KA.W, KA.H)), (0, 0))
    s = BATTLE_H / KA.H
    big = room.resize((int(round(KA.W * s)), BATTLE_H), Image.LANCZOS)
    LAYOUT['battle'] = dict(rect=[0, 0, W, BATTLE_H], kitchen_scale=round(s, 4), kitchen_crop_x=0,
                            ground_y=int(round(KA.lay['ground_y'] * s)), cherry_x=int(round(330 * EK.SC * s)))
    return big.crop((0, 0, W, BATTLE_H))


def top_bar(screen):
    d = ImageDraw.Draw(screen)
    pill = art('panels/pill_dark.png')
    y, ph = 42, 72
    items = [('power', 'icons/power.png', '1,250', 24, 300), ('coins', 'icons/coin.png', '973', 352, 272),
             ('sugar', 'icons/sugar_cube.png', '120', 650, 254)]
    for key, icon, val, x, w in items:
        p = three_slice(pill, w, ph, 55, 55)
        place(screen, p, x, y, f'top_{key}_pill')
        ic = scale_to(art(icon), h=96)
        place(screen, ic, x - 14, y + ph / 2 - 48, f'top_{key}_icon')
        text(d, (x + w / 2 + 30, y + ph / 2 + 2), val, 42, WHITE, 4, 'mm')
    menu = scale_to(art('buttons/button_menu.png'), h=96)
    place(screen, menu, W - 24 - menu.width, 30, 'top_menu_button')


def quest(screen):
    d = ImageDraw.Draw(screen)
    note = scale_to(art('panels/quest_note.png'), w=250)
    x, y = W - 24 - note.width, 250
    place(screen, note, x, y, 'quest_note')
    cx = x + note.width / 2 + 4
    text(d, (cx, y + 92), 'Quest 3', 34, BROWN, 0, 'mm')
    text(d, (cx, y + 138), 'Pop 20 ants', 30, DARK_BROWN, 0, 'mm')
    text(d, (cx, y + 182), '12/20', 34, (64, 140, 60, 255), 0, 'mm')
    cube = scale_to(art('icons/sugar_cube.png'), h=50)
    place(screen, cube, cx - 58, y + 205, 'quest_reward_icon')
    text(d, (cx + 4, y + 231), '50', 34, DARK_BROWN, 0, 'lm')
    badge = scale_to(art('icons/alert_badge.png'), h=62)
    place(screen, badge, x + note.width - 44, y - 8, 'quest_alert_badge')
    text(d, (x + note.width - 44 + badge.width / 2, y - 8 + badge.height / 2), '!', 40, WHITE, 4, 'mm')
    tab = scale_to(art('buttons/side_tab.png'), h=92)
    place(screen, tab, W - tab.width + 6, 560, 'side_tab')


def skills(screen):
    d = ImageDraw.Draw(screen)
    y, s, gap, x = BATTLE_H - 128, 112, 12, 24
    for i in range(6):
        img = art('buttons/skill_slot_add.png' if i == 0 else 'buttons/skill_slot_locked.png')
        place(screen, scale_to(img, w=s), x + i * (s + gap), y, f'skill_slot_{i + 1}')
    auto = scale_to(art('buttons/button_auto.png'), h=116)
    ax = W - 30 - auto.width
    place(screen, auto, ax, y - 6, 'auto_button')
    text(d, (ax + auto.width / 2, y - 6 + auto.height - 10), 'AUTO', 30, WHITE, 4, 'mm')


def bottom(screen):
    d = ImageDraw.Draw(screen)
    board = nine_slice(art('panels/bottom_panel_board.png'), W, H - BATTLE_H + 30, 70)
    place(screen, board, 0, BATTLE_H - 14, 'bottom_panel')
    rows = [('stat_damage', 'Damage', '450', 44, '99', True), ('stat_hp', 'Health', '240', 14, '26', True),
            ('stat_hp_regen', 'Health Regen', '0.7%/s', 0, '10', True), ('stat_fire_rate', 'Fire Rate', '1.2/s', 3, '1.2K', False),
            ('stat_crit_chance', 'Crit Chance', '5%', 0, '40', True)]
    card_art = art('panels/upgrade_card.png')
    x0, y0, rh, gap = 42, BATTLE_H + 36, 156, 12
    for i, (icon, name, val, lv, cost, can) in enumerate(rows):
        y = y0 + i * (rh + gap)
        card = three_slice(card_art, W - 2 * x0, rh, 170, 50)
        place(screen, card, x0, y, f'upgrade_row_{i + 1}')
        k = rh / card_art.height
        cx, cy = x0 + 85 * k, y + 76 * k                     # the card's round icon spot
        ic = art(f'icons/{icon}.png')
        ic = scale_to(ic, w=86) if ic.width >= ic.height * 1.2 else scale_to(ic, h=78)
        place(screen, ic, cx - ic.width / 2, cy - ic.height / 2 - 4, f'upgrade_row_{i + 1}_icon')
        text(d, (cx, cy + 50), f'Lv {lv}', 30, WHITE, 4, 'mm')
        tx = x0 + 168
        d.line([(tx - 14, y + 30), (tx - 14, y + rh - 42)], fill=(200, 170, 130, 255), width=4)
        text(d, (tx + 8, y + 50), name, 34, BROWN, 0, 'lm')
        text(d, (tx + 8, y + 98), val, 50, DARK_BROWN, 0, 'lm')
        btn = three_slice(art('buttons/button_green.png' if can else 'buttons/button_grey.png'), 262, 122, 60, 60)
        bx, by = W - x0 - 26 - btn.width, y + (rh - 22 - btn.height) / 2 + 4
        place(screen, btn, bx, by, f'upgrade_row_{i + 1}_button')
        text(d, (bx + btn.width / 2, by + 38), 'Upgrade', 34, WHITE, 4, 'mm')
        coin = scale_to(art('icons/coin.png'), h=40)
        cw = d.textlength(cost, font=font(34))
        sx = bx + btn.width / 2 - (coin.width + 8 + cw) / 2
        place(screen, coin, sx, by + 62)
        text(d, (sx + coin.width + 8, by + 82), cost, 34, WHITE if can else (235, 235, 235, 255), 4, 'lm')
    # the tab bar
    tabs = [('hero', 'Hero'), ('weapons', 'Guns'), ('friends', 'Friends'), ('skills', 'Skills'), ('areas', 'Areas'),
            ('shop', 'Shop')]
    tw, th, ty = W / 6, 176, H - 176
    bar = Image.new('RGBA', (W, th + 10), (92, 58, 34, 255))
    place(screen, bar, 0, ty - 6, 'tab_bar')
    for i, (key, label) in enumerate(tabs):
        sel = i == 0
        t = nine_slice(art('tabs/tab_selected.png' if sel else 'tabs/tab_normal.png'), tw - 8, th + (10 if sel else 0), 40)
        tx_, ty_ = i * tw + 4, ty - (14 if sel else 0)
        place(screen, t, tx_, ty_, f'tab_{key}')
        ic = scale_to(art(f'tabs/tab_icon_{key}.png'), h=92)
        if ic.width > tw - 40:
            ic = scale_to(ic, w=tw - 40)
        place(screen, ic, tx_ + (tw - 8) / 2 - ic.width / 2, ty_ + 18 + (92 - ic.height) / 2, f'tab_{key}_icon')
        text(d, (tx_ + (tw - 8) / 2, ty_ + 138), label, 30, DARK_BROWN, 0, 'mm')
        if not sel:
            lock = scale_to(art('icons/padlock.png'), h=54)
            place(screen, lock, tx_ + tw - 8 - lock.width - 6, ty_ + 8, f'tab_{key}_lock')


def main():
    screen = Image.new('RGBA', (W, H), (92, 58, 34, 255))
    screen.alpha_composite(battle(), (0, 0))
    hud = HUD.LineHUD('Kitchen', 1, 8)
    line_layer = Image.new('RGBA', (W, H))
    hud.draw(line_layer, 6, top_frac=150 / H)
    screen.alpha_composite(line_layer)
    a = np.asarray(line_layer)[..., 3] > 0
    ys, xs = np.nonzero(a)
    LAYOUT['stage_line'] = [int(xs.min()), int(ys.min()), int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)]
    top_bar(screen)
    quest(screen)
    bottom(screen)
    skills(screen)                                  # the skill row sits over the board's top rim
    out = screen.convert('RGB')
    out.save(M + 'main_screen_mockup.png')
    json.dump(dict(screen=[W, H], note='x, y, width, height in px on a 1080 x 1920 portrait screen', **LAYOUT),
              open(M + 'layout.json', 'w'), indent=1)
    return out


if __name__ == '__main__':
    main()
    print('ok')
