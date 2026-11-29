"""Phone videos to choose how ants die: the cherry fires its AK at ants, seen close to the ants, one video per
death style, plus a poster frame of each."""
import os
import sys
sys.path.insert(0, '/home/claude/scripts')
import shoot_preview as SP
from make_videos import encode

OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/squished_assets/shoot/death_choice'
os.makedirs(OUT, exist_ok=True)
POSTER = {'ko': 60, 'ghost': 55, 'pieces': 52, 'squash': 50}
box = (620, SP.GROUND - 300, 1420, SP.GROUND + 60)
for style in sys.argv[2].split(',') if len(sys.argv) > 2 else ('ko', 'ghost', 'pieces'):
    frames = SP.main('cherry', 'ak47', '/tmp/_d.gif', death=style, view=(box, 1080), total=112,
                     bursts=[(34, 3), (72, 3)], ants_at=(0, 36))
    encode(frames, f'{OUT}/death_{style}.mp4', loops=2)
    frames[POSTER[style]].convert('RGB').save(f'{OUT}/death_{style}.jpg', quality=85)
    print(style, frames[0].size, round(os.path.getsize(f'{OUT}/death_{style}.mp4') / 1e6, 2), 'MB')
