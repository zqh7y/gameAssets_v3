"""Locate the open mouth (gap between the mandibles) at the front of an ant bite drawing."""
import numpy as np


def find_mouth(body, core):
    a = body[..., 3] > 128
    ys, xs = np.where(a)
    xmax, xmin = xs.max(), xs.min()
    W = xmax - xmin
    cy_, cx_ = np.where(core)
    front = cx_ > xmax - 0.30 * W
    hy = cy_[front]
    head_top, head_bot, head_cy = hy.min(), hy.max(), hy.mean()
    gaps = []
    for x in range(xmax, int(xmax - 0.22 * W), -1):
        rows = np.where(a[:, x])[0]
        if len(rows) < 2:
            continue
        runs = np.split(rows, np.where(np.diff(rows) > 1)[0] + 1)
        for r1, r2 in zip(runs[:-1], runs[1:]):
            g0, g1 = r1[-1] + 1, r2[0] - 1
            if g1 - g0 >= 2 and g0 >= head_cy and g1 <= head_bot + 8:
                gaps.append((x, g0, g1))
    if not gaps:
        return None
    gx = np.array([g[0] for g in gaps])
    gy = np.array([(g[1] + g[2]) / 2 for g in gaps])
    gh = np.array([g[2] - g[1] for g in gaps])
    return dict(x0=int(gx.min()), x1=int(gx.max()), y=float(np.median(gy)), h=float(gh.max()),
                head=(int(head_top), int(head_bot), float(head_cy)))
