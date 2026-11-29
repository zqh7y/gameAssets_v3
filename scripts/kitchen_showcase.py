"""The chosen kitchen battle area, alive, with a fight on it: clouds drift past the window, the basil sways, the
kettle steams, dust glints in the sun, and the cherry holds the counter against ants that pop apart.
Streams the frames straight into the video, so memory stays small.
Also writes the living kitchen alone as a GIF (like the garden one) and a poster picture."""
import os
import subprocess
import sys
import numpy as np
from PIL import Image

sys.path.insert(0, '/home/claude/scripts')
import kitchen_anim as KA
import shoot_preview as SP
import stage_hud as HUD
from gif_tools import save_gif

K = '/home/claude/squished_assets/battle_area/kitchen/'
FPS = 24
N = int(KA.T * FPS)                       # one full 16 s loop of the room
SC = 0.58                                 # fight scene px -> picture px (as in the A-D previews)
BW, BH = KA.W, KA.H
GROUND = KA.lay['ground_y']
OUT_W = 960
SP.SCENE_W, SP.SCENE_H = int(BW / SC), int(BH / SC)
SP.GROUND = int(675 / SC)
SP.SPLASH_FLAT = 0.5
DY = GROUND - 675
WAVE_CLEARED = []                         # frames where a wave is cleared (the banner's number goes up)
ONLY_BATTLE = 'battle' in sys.argv[1:]


def open_video(path, w, h):
    return subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}',
                             '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '23',
                             '-profile:v', 'main', '-level', '3.1', '-g', '48', '-pix_fmt', 'yuv420p',
                             '-movflags', '+faststart', '-an', path], stdin=subprocess.PIPE)


def main():
    oh = int(round(BH * OUT_W / BW)) // 2 * 2
    vid = open_video(K + 'kitchen_battle.mp4', OUT_W, oh)
    poster = {}
    hud = HUD.LineHUD('Kitchen', 1, 1)

    def on_frame(f, fight):
        bg = KA.frame(f / FPS)
        fr = fight.resize((BW, BH), Image.LANCZOS)
        if DY >= 0:
            bg.alpha_composite(fr.crop((0, 0, BW, BH - DY)), (0, DY))
        else:
            bg.alpha_composite(fr.crop((0, -DY, BW, BH)), (0, 0))
        out = bg.convert('RGB').resize((OUT_W, oh), Image.LANCZOS)
        done = sum(1 for t in WAVE_CLEARED if f >= t)                  # every second ant that pops clears a wave
        hud.set(*HUD.floor_wave(1, 1, done), f)
        hud.draw(out, f)
        vid.stdin.write(np.asarray(out).tobytes())
        if f == 104:
            poster['img'] = out

    # a stream of ants walking in; the cherry fires a burst at each
    ants = tuple(range(0, N - 130, 40))          # a new ant every 40 frames; each walks about half way in
    bursts = [(95 + 40 * k, 2) for k in range(len(ants))]   # ... before a 4-shot burst pops it
    WAVE_CLEARED[:] = [95 + 40 * k + 14 for k in range(1, len(ants), 2)]
    SP.main('cherry', 'ak47', '/tmp/_kb.gif', total=N, fruit_x=330, ants_at=ants, ant_speed=11.0,
            bursts=bursts, transparent=True, on_frame=on_frame)
    vid.stdin.close()
    vid.wait()
    poster['img'].save(K + 'kitchen_battle.jpg', quality=85)
    if ONLY_BATTLE:
        print('kitchen_battle.mp4', round(os.path.getsize(K + 'kitchen_battle.mp4') / 1e6, 2), 'MB')
        return
    # close-up of everything that moves, no fighters: the left of the counter above the right, for a phone screen
    a_box, b_box = (0, 150, 700, 545), (640, 0, 1376, 545)
    ha = int(round((a_box[3] - a_box[1]) * OUT_W / (a_box[2] - a_box[0]))) // 2 * 2
    hb = int(round((b_box[3] - b_box[1]) * OUT_W / (b_box[2] - b_box[0]))) // 2 * 2
    close = open_video(K + 'kitchen_closeup.mp4', OUT_W, ha + hb + 8)
    for i in range(N):
        fr = KA.frame(i / FPS).convert('RGB')
        out = Image.new('RGB', (OUT_W, ha + hb + 8), (52, 36, 22))
        out.paste(fr.crop(a_box).resize((OUT_W, ha), Image.LANCZOS), (0, 0))
        out.paste(fr.crop(b_box).resize((OUT_W, hb), Image.LANCZOS), (0, ha + 8))
        close.stdin.write(np.asarray(out).tobytes())
        if i == 5:
            out.save(K + 'kitchen_closeup.jpg', quality=85)
    close.stdin.close()
    close.wait()
    # the room alone, as a GIF (12.5 fps, half size)
    n_gif = 200
    gif = [KA.frame(i * KA.T / n_gif).convert('RGB').resize((BW // 2, BH // 2), Image.LANCZOS) for i in range(n_gif)]
    save_gif(gif, K + 'kitchen_animated.gif', duration=int(1000 * KA.T / n_gif))
    for f in ('kitchen_battle.mp4', 'kitchen_closeup.mp4', 'kitchen_animated.gif'):
        print(f, round(os.path.getsize(K + f) / 1e6, 2), 'MB')


if __name__ == '__main__':
    main()
