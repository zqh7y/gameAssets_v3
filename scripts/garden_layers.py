"""Split the approved garden background (garden_area_v3_simple.png, 1376 x 768) into animation layers:
sky gradient, cloud sprites, back plate (hedge, fence, ground, mushroom, stones, leaf; plants removed),
plants (grass blades, clovers, flowers: the things that sway) and front objects (mushroom, stones, leaf,
drawn again on top so swaying blades behind them stay behind them)."""
import json
import os
import numpy as np
import cv2
from PIL import Image
from scipy import ndimage as ndi

SRC = '/home/claude/squished_assets/side_area/garden_area_v3_simple.png'
OUT = '/home/claude/squished_assets/side_area/layers'
im = np.asarray(Image.open(SRC).convert('RGB')).astype(np.float32)
H, W, _ = im.shape
r, g, b = im[..., 0], im[..., 1], im[..., 2]
lum = 0.299 * r + 0.587 * g + 0.114 * b
YY, XX = np.mgrid[0:H, 0:W]

# ---- ink (outline) pixels: thin lines darker than their surroundings, or very dark
med = ndi.median_filter(lum, size=9)
ink = (lum < med - 22) | (lum < 72)

# ---- sky (+ clouds): flood from the top through light bluish pixels; rows above the first foreground are all sky
fg_like = ((b < r - 5) | ((g > b + 25) & (g > r + 20))) & (lum < 215)
rows_fg = np.where(fg_like[:, :].any(1))[0]
first_fg = int(rows_fg[rows_fg > 120].min())
Y_CUT = first_fg - 2
sky_pass = (b > r + 8) & (lum > 175)
sky_pass[:Y_CUT] = True
lab, n = ndi.label(sky_pass)
top_ids = np.unique(lab[0][lab[0] > 0])
sky = np.isin(lab, top_ids)
sizes_s = ndi.sum(sky_pass, lab, range(1, n + 1))
cms = ndi.center_of_mass(sky_pass, lab, range(1, n + 1))
extra = [i + 1 for i, (s_, cm) in enumerate(zip(sizes_s, cms)) if s_ > 60 and cm[1] > 740]
sky |= np.isin(lab, extra)

# ---- clean sky gradient: per-row mode of the sky colour (clouds never cover a whole row)
grad = np.zeros((H, 3), np.float32)
for y in range(H):
    pix = im[y][sky[y] & (b[y] > r[y] + 30) & (lum[y] > 190)]
    if len(pix) < 20:
        grad[y] = grad[y - 1]
        continue
    q = (pix // 4).astype(int)
    keys = q[:, 0] * 4096 + q[:, 1] * 64 + q[:, 2]
    k = np.bincount(keys - keys.min()).argmax() + keys.min()
    grad[y] = pix[keys == k].mean(0)
grad = ndi.uniform_filter1d(grad, 9, axis=0)

# ---- clouds: pixels in the cut rows that differ from the clean sky
diff = np.abs(im - grad[:, None, :]).max(-1)
core = (diff > 18) & (YY < Y_CUT)
core = ndi.binary_opening(core, iterations=1)
core = ndi.binary_fill_holes(core)
cloud_area = ndi.binary_dilation(core, iterations=2)
# clean sky: the real sky pixels; behind the clouds each row is filled by interpolating its own sky on both sides
sky_clean = np.repeat(grad[:, None, :], W, axis=1)
sky_clean[sky] = im[sky]
avoid = ndi.binary_dilation(cloud_area, iterations=3)
xs_all = np.arange(W)
for y in np.where(avoid.any(1))[0]:
    known = sky[y] & ~avoid[y]
    if known.sum() < 10:
        sky_clean[y, avoid[y]] = grad[y]
        continue
    kx = xs_all[known]
    for ch in range(3):
        sky_clean[y, avoid[y], ch] = np.interp(xs_all[avoid[y]], kx, im[y, known, ch])
lab_c, nc = ndi.label(cloud_area)
clouds = []
for i, sl in enumerate(ndi.find_objects(lab_c), 1):
    reg = lab_c[sl] == i
    if reg.sum() < 400:
        continue
    y0, x0 = sl[0].start, sl[1].start
    p = im[sl]
    s_ = sky_clean[sl]
    inner = core[sl] & reg
    ref = 58.0                                  # how far the darkest cloud outline sits from the sky
    a = np.clip(np.abs(p - s_).max(-1) / ref, 0, 1)
    a[inner] = 1.0
    a[~reg] = 0.0
    c = np.where(a[..., None] > 0.02, (p - (1 - a[..., None]) * s_) / np.maximum(a[..., None], 0.02), 0)
    clouds.append(dict(x=int(x0), y=int(y0), rgba=np.dstack([np.clip(c, 0, 255) * (a[..., None] > 0), a * 255]).astype(np.uint8),
                       cut_left=bool(x0 == 0), cut_right=bool(sl[1].stop == W), cut_top=bool(y0 == 0)))

np.save('/tmp/gl_ink.npy', ink); np.save('/tmp/gl_sky.npy', sky); np.save('/tmp/gl_grad.npy', grad)
print('Y_CUT', Y_CUT, 'clouds', [(c['x'], c['y'], c['rgba'].shape[1], c['rgba'].shape[0], c['cut_left'], c['cut_right'], c['cut_top']) for c in clouds])
os.makedirs(OUT, exist_ok=True)
for k, c in enumerate(clouds):
    Image.fromarray(c['rgba'], 'RGBA').save(f'/tmp/cloud_raw_{k}.png')
json.dump([{k: v for k, v in c.items() if k != 'rgba'} for c in clouds], open('/tmp/clouds_raw.json', 'w'))

# ======================= plants vs. still background =======================
green = (g > r + 8) & (g > b + 8)
band = (YY >= 210) & (YY < 586)                    # rows where plants can be; below 586 is the dirt lane
ink_block = ndi.binary_dilation(ink, iterations=1)

def flood(passable, seeds):
    lab_, _ = ndi.label(passable)
    ids = {int(lab_[y, x]) for x, y in seeds if lab_[y, x] > 0}
    return np.isin(lab_, list(ids))

def near(c, tol):
    return np.sqrt(((im - np.array(c, np.float32)) ** 2).sum(-1)) < tol

# hedge: flat green + its darker lower shade + the light band along its top edge
hedge_pass = (near((71, 159, 68), 26) | near((57, 120, 54), 22) | near((105, 178, 88), 24)) & ~ink_block & ~sky
hedge = flood(hedge_pass, [(400, 200), (120, 200), (650, 200), (300, 175), (600, 176)])
# fence: tan planks
fence_pass = near((192, 160, 123), 30) & ~ink_block
lab_f, nf = ndi.label(fence_pass)
sz_f = ndi.sum(fence_pass, lab_f, range(1, nf + 1))
cm_f = ndi.center_of_mass(fence_pass, lab_f, range(1, nf + 1))
fence = np.isin(lab_f, [i + 1 for i, (s_, cm) in enumerate(zip(sz_f, cm_f)) if s_ > 150 and cm[1] > 745 and cm[0] < 470])

# still objects: mushroom, stones, leaf (everything not green inside their boxes, holes filled)
boxes = [(250, 250, 548, 562), (430, 495, 652, 566), (728, 518, 797, 562), (780, 418, 1022, 572)]
obj = np.zeros((H, W), bool)
for x0, y0, x1, y1 in boxes:
    m = np.zeros((H, W), bool)
    m[y0:y1, x0:x1] = True
    cand = m & ~green & ~sky & ~fence
    lab_o, no = ndi.label(cand)
    if no == 0:
        continue
    sizes = ndi.sum(cand, lab_o, range(1, no + 1))
    keep = np.isin(lab_o, [i + 1 for i, s_ in enumerate(sizes) if s_ > 150])
    keep = ndi.binary_closing(keep, iterations=2)
    keep = ndi.binary_fill_holes(keep)
    obj |= keep
# their outlines: non-green ink right next to them
obj |= ndi.binary_dilation(obj, iterations=3) & ink & ~green
obj = ndi.binary_fill_holes(obj)

background = sky | hedge | fence | obj
mx, mn = im.max(-1), im.min(-1)
sat = (mx - mn) / np.maximum(mx, 1)
tan_like = (r > g) & (g > b) & (sat < 0.48) & (lum > 80) & (lum < 215) & (XX > 740)    # fence wood and its soft edges
near_wood = ndi.binary_dilation(fence | tan_like, iterations=4)
olive_edge = near_wood & (sat < 0.33) & (b < np.minimum(r, g))          # soft edge between hedge outline and wood
plant_fill = band & ~background & ~ink & ~tan_like & ~olive_edge
plant_fill = ndi.binary_opening(plant_fill, iterations=1)                   # drop 1-2 px slivers along outlines
lab_p, npl = ndi.label(plant_fill)
sizes = ndi.sum(plant_fill, lab_p, range(1, npl + 1))
plant_fill = np.isin(lab_p, [i + 1 for i, s_ in enumerate(sizes) if s_ >= 12])
dark_green_ink = ink & (g > r + 12)
plant_ink = band & ~obj & ((dark_green_ink & ndi.binary_dilation(plant_fill, iterations=6)) |
                           (ink & ~dark_green_ink & ndi.binary_dilation(plant_fill, iterations=2)))
plants = plant_fill | plant_ink
plants = ndi.binary_fill_holes(plants) & band & ~obj & ~sky & ~fence & ~tan_like
plants = (ndi.binary_dilation(plants, iterations=1) & band & ~obj & ~sky & ~fence) | plants   # soft edge pixels
lab_q, nq = ndi.label(plants)
sz_q = ndi.sum(plants, lab_q, range(1, nq + 1))
plants = np.isin(lab_q, [i + 1 for i, s_ in enumerate(sz_q) if s_ >= 250])  # stray bits stay still
np.save('/tmp/gl_plants.npy', plants); np.save('/tmp/gl_obj.npy', obj); np.save('/tmp/gl_hedge.npy', hedge)
np.save('/tmp/gl_fence.npy', fence)

vis = im.copy()
vis[plants] = vis[plants] * 0.35 + np.array([255, 0, 255]) * 0.65
vis[obj] = vis[obj] * 0.35 + np.array([0, 230, 255]) * 0.65
vis[fence] = vis[fence] * 0.5 + np.array([255, 160, 0]) * 0.5
vis[sky] = vis[sky] * 0.6 + np.array([0, 0, 255]) * 0.4
Image.fromarray(vis.astype(np.uint8)).save('/tmp/gl_vis.png')
print('plants px', int(plants.sum()), 'objects px', int(obj.sum()))

# ======================= layers =======================
def rgba(arr_rgb, alpha):
    a = np.clip(np.asarray(alpha, np.float32), 0, 1)
    return np.dstack([np.clip(arr_rgb, 0, 255) * (a[..., None] > 0), a * 255]).astype(np.uint8)

im8 = im.astype(np.uint8)
inp_mask = (plants * 255).astype(np.uint8)
back_rgb = cv2.inpaint(im8, inp_mask, 5, cv2.INPAINT_TELEA).astype(np.float32)
Image.fromarray(rgba(back_rgb, ~sky), 'RGBA').save(f'{OUT}/back.png')
Image.fromarray(rgba(im, plants), 'RGBA').save(f'{OUT}/plants.png')
Image.fromarray(rgba(im, obj), 'RGBA').save(f'{OUT}/front.png')
Image.fromarray(np.clip(sky_clean, 0, 255).astype(np.uint8)).save(f'{OUT}/sky.png')

# clouds: the ones cut by the left or right picture edge are completed by mirroring them at that edge
meta = []
for k, c in enumerate(clouds):
    spr, x = c['rgba'], c['x']
    if c['cut_left']:
        spr = np.concatenate([spr[:, ::-1], spr], 1)
        x -= c['rgba'].shape[1]
    elif c['cut_right']:
        spr = np.concatenate([spr, spr[:, ::-1]], 1)
    Image.fromarray(spr, 'RGBA').save(f'{OUT}/cloud_{k}.png')
    meta.append(dict(file=f'cloud_{k}.png', x=int(x), y=int(c['y']), w=int(spr.shape[1]), h=int(spr.shape[0])))
json.dump(dict(width=W, height=H, sky_rows=Y_CUT, clouds=meta), open(f'{OUT}/layout.json', 'w'), indent=1)
print('layers saved', meta)
