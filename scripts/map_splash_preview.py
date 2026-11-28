"""Map preview with the varied death splashes: the same unit leaves a different splash each time
(random variant, turn, mirror and a little size change), drawn on the floor under bushes and boxes."""
import json
import os
import subprocess
import numpy as np

M = '/home/claude/squished_assets/marks'
rng = np.random.default_rng(7)
# (unit, x, y) on the 768 x 1376 map
spots = [('ant_small', 250, 150), ('ant_small', 420, 92), ('ant_fast', 520, 196), ('ant_strong', 370, 282),
         ('ant_queen', 628, 318), ('ant_small', 120, 330),
         ('malina', 140, 560), ('malina_mini', 262, 610), ('malina_mini', 318, 528), ('avocado', 398, 618),
         ('avocado_pit', 482, 650), ('grape', 640, 560),
         ('tomato', 214, 900), ('potato', 610, 860), ('tomato', 420, 830),
         ('cherry', 300, 1090), ('grape', 500, 1170), ('cherry', 676, 1230), ('cherry', 130, 1250),
         ('ant_fast', 560, 1010)]
used = {}
marks = []
for unit, x, y in spots:
    v = int(rng.integers(0, 8))
    while v in used.get(unit, []):                    # same unit on the map -> always a different splash
        v = int(rng.integers(0, 8))
    used.setdefault(unit, []).append(v)
    marks.append(dict(file=f'{M}/{unit}_splash_{v}.png', x=x + float(rng.uniform(-12, 12)), y=y + float(rng.uniform(-12, 12)),
                      scale=0.33 * float(rng.uniform(0.92, 1.08)), flip=bool(rng.random() < 0.5),
                      rot=float(rng.uniform(0, 360))))
out = '/home/claude/squished_assets/map_v3/map_splashes_preview.png'
env = dict(os.environ, MODE='front', RAISE='10', MARKS=json.dumps(marks))
subprocess.run(['python3', '/home/claude/scripts/map_marks.py', out], env=env, check=True, stdout=subprocess.DEVNULL)
print(out, {k: v for k, v in used.items()})
