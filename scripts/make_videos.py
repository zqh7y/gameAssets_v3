"""MP4 versions of the shooting previews, for watching on a phone: per fruit the action with ants and a recoil
close-up, plus a poster picture of each (a frame with a shot in it)."""
import os
import subprocess
import sys
import numpy as np
from PIL import Image

sys.path.insert(0, '/home/claude/scripts')
import shoot_preview as SP

OUT = '/home/claude/squished_assets/shoot/video'
ITEMS = [('grape', 'm4a1'), ('cherry', 'ak47'), ('malina', 'shotgun'), ('malina_mini', 'pistol'), ('tomato', 'uzi'),
         ('potato', 'rpg'), ('avocado', 'sniper')]
POSTER = {'ak47': 13, 'm4a1': 13, 'uzi': 13, 'pistol': 12, 'shotgun': 16, 'sniper': 14, 'rpg': 10}


def encode(frames, path, fps=24, loops=2):
    w, h = frames[0].size
    w2, h2 = w - w % 2, h - h % 2
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w2}x{h2}',
                          '-r', str(fps), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20',
                          '-pix_fmt', 'yuv420p', '-movflags', '+faststart', path], stdin=subprocess.PIPE)
    for _ in range(loops):
        for f in frames:
            p.stdin.write(np.asarray(f.convert('RGB'))[:h2, :w2].tobytes())
    p.stdin.close()
    p.wait()


if __name__ == '__main__':
    OUT = sys.argv[1] if len(sys.argv) > 1 else OUT
    os.makedirs(OUT, exist_ok=True)
    for fruit, gun in ITEMS:
        SP.main(fruit, gun, f'/tmp/_v_{fruit}.gif', fruit_x={'rpg': 380, 'sniper': 300}.get(gun, 250))
        full = SP.main.full
        action = [f.resize((1080, int(round(f.height * 1080 / f.width))), Image.LANCZOS) for f in full]
        close = [f.crop(SP.main.close_box) for f in full]
        encode(action, f'{OUT}/{fruit}_{gun}_action.mp4')
        encode(close, f'{OUT}/{fruit}_{gun}_recoil.mp4')
        k = POSTER[gun]
        action[k].convert('RGB').save(f'{OUT}/{fruit}_{gun}_action.jpg', quality=85)
        close[k].convert('RGB').save(f'{OUT}/{fruit}_{gun}_recoil.jpg', quality=85)
        sz = sum(os.path.getsize(f'{OUT}/{fruit}_{gun}_{t}.mp4') for t in ('action', 'recoil'))
        print(fruit, gun, action[0].size, close[0].size, round(sz / 1e6, 2), 'MB')
