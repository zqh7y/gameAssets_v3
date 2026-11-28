import sys, os, json
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

prev, out = sys.argv[1], sys.argv[2]

def load(name):
    return np.array(Image.open(os.path.join(prev, name)).convert("RGB")).astype(np.int16)

def components(a, thresh=215, dil=4, min_area=120):
    ink = a.min(axis=2) < thresh
    grown = ndi.binary_dilation(ink, iterations=dil)
    lab, n = ndi.label(grown)
    res = []
    for i, sl in enumerate(ndi.find_objects(lab), start=1):
        area = int((lab[sl] == i).sum())
        if area < min_area:
            continue
        y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop
        res.append(dict(x0=x0, y0=y0, x1=x1, y1=y1, cx=(x0 + x1) / 2, cy=(y0 + y1) / 2, area=area))
    return res

def cutout(a, c, pad=3, white=232):
    H, W, _ = a.shape
    x0, y0 = max(0, c["x0"] - pad), max(0, c["y0"] - pad)
    x1, y1 = min(W, c["x1"] + pad), min(H, c["y1"] + pad)
    crop = a[y0:y1, x0:x1].copy()
    mn = crop.min(axis=2)
    whiteish = mn >= white
    lab, n = ndi.label(whiteish)
    border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    bg = np.isin(lab, list(border))
    # soft edge: pixels next to the background get alpha from how dark they are
    near = ndi.binary_dilation(bg, iterations=2) & ~bg
    alpha = np.full(mn.shape, 255, np.float32)
    alpha[bg] = 0
    soft = np.clip((255 - mn[near]) / (255 - 150), 0, 1) * 255
    alpha[near] = np.minimum(alpha[near], soft)
    rgb = crop.astype(np.uint8)
    # pull semi-transparent edge pixels toward the dark outline so no white halo shows
    edge = (alpha > 0) & (alpha < 250)
    rgb[edge] = (rgb[edge] * 0.35).astype(np.uint8)
    rgba = np.dstack([rgb, alpha.astype(np.uint8)])
    return Image.fromarray(rgba, "RGBA")

def pick(comps, x, y):
    return min(comps, key=lambda c: (c["cx"] - x) ** 2 + (c["cy"] - y) ** 2)

report = {}
def save(img, name):
    img.save(os.path.join(out, name + ".png"))
    report[name] = img.size

# tiles: 3 bushes top row, 2 boxes + cracked box bottom row
a = load("09_bush_box_tiles.png")
cs = components(a)
top = sorted([c for c in cs if c["cy"] < 214], key=lambda c: c["cx"])
bot = sorted([c for c in cs if c["cy"] >= 214], key=lambda c: c["cx"])
for i, c in enumerate(top[:3]):
    save(cutout(a, c), f"bush_{i+1}")
for i, c in enumerate(bot[:3]):
    save(cutout(a, c), ["box_1", "box_2", "box_cracked"][i])

# approved box from the box + bush sheet
a = load("02_box_bush_approved.png")
cs = sorted(components(a), key=lambda c: -c["area"])[:2]
cs = sorted(cs, key=lambda c: c["cx"])
save(cutout(a, cs[0]), "box_approved")
save(cutout(a, cs[1]), "bush_approved")

# grass marks: bottom row of the silhouette sheet
a = load("11_effect_shapes_black.png")
cs = components(a, dil=2, min_area=20)
grass = sorted([c for c in cs if c["cy"] > 330], key=lambda c: c["cx"])
for i, c in enumerate(grass[:10]):
    save(cutout(a, c, white=200), f"grass_{i+1:02d}")
splats = sorted([c for c in cs if c["cy"] < 140 and c["area"] > 800], key=lambda c: c["cx"])
for i, c in enumerate(splats[:6]):
    save(cutout(a, c, white=200), f"splat_{i+1:02d}")

# characters (full, with legs) from the top rows of each sheet
sheets = {
  "01_cherry_small_ant.png": [("cherry", 0.39, 0.20), ("ant_small", 0.62, 0.25)],
  "03_raspberry_mini.png": [("malina", 0.32, 0.22), ("malina_mini", 0.69, 0.25)],
  "04_avocado_pit.png": [("avocado", 0.40, 0.22), ("avocado_pit", 0.61, 0.24)],
  "05_grape_tomato.png": [("grape", 0.39, 0.25), ("tomato", 0.62, 0.25)],
  "06_potato_fast_ant.png": [("potato", 0.39, 0.22), ("ant_fast", 0.66, 0.22)],
  "07_strong_ant_queen.png": [("ant_strong", 0.18, 0.25), ("ant_queen", 0.18, 0.72)],
}
for sheet, wanted in sheets.items():
    a = load(sheet)
    H, W, _ = a.shape
    cs = components(a, dil=3)
    for name, fx, fy in wanted:
        c = pick(cs, fx * W, fy * H)
        save(cutout(a, c), name)

print(json.dumps(report, indent=0))
