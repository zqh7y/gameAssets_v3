"""Check every two-handed gun hold: each hand sits on its grip, and each arm is no longer than the real arm."""
import sys
import numpy as np
sys.path.insert(0, '/home/claude/scripts')
import rig_fruit_weapon as RW

calls = []
_ik = RW.ik


def spy(S, T, L1, L2, side):
    pts = _ik(S, T, L1, L2, side)
    calls.append(pts)
    return pts


RW.ik = spy
ok_all = True
for fruit, gun in [('grape', 'm4a1'), ('cherry', 'ak47'), ('malina', 'shotgun'), ('potato', 'rpg'), ('avocado', 'sniper')]:
    calls.clear()
    RW.hold(fruit, gun, out_name=f'_check_{fruit}')
    rep, arm = RW.hold.reach
    lines = []
    for S, E, T in calls:
        drawn = np.hypot(*np.subtract(E, S)) + np.hypot(*np.subtract(T, E))      # length of the drawn arm
        reach = np.hypot(*np.subtract(T, S))                                     # shoulder to hand
        ok = reach <= arm + 0.5 and drawn <= arm + 0.5
        ok_all &= ok
        lines.append(f'hand {reach:5.1f}px from shoulder, arm drawn {drawn:5.1f}px of {arm:5.1f}px {"OK" if ok else "TOO LONG"}')
    if len(calls) != 2:
        ok_all = False
        lines.append(f'expected 2 arms, found {len(calls)}')
    print(f'{fruit:8s} {gun:8s}', ' | '.join(lines))
print('ALL OK' if ok_all else 'PROBLEMS FOUND')
