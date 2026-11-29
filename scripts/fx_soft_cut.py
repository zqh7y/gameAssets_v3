"""Cut a glowing effect (soft edges, partly without outline) from a white-background Gemini sheet.

Parts enclosed by the dark outline stay solid; the open glow fades out by how far it is from white, and its colour
is un-mixed from the white background so it looks right on any floor.

usage: python3 fx_soft_cut.py sheet.png x0 y0 x1 y1 out.png [solid_from]
"""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi


def soft_cut(rgb, solid_from=150.0):
    rgb = rgb.astype(float)
    mn = rgb.min(-1)
    lum = rgb.mean(-1)
    soft = np.clip((255.0 - mn) / (255.0 - solid_from), 0, 1)
    ink = lum < 90
    body = ndi.binary_fill_holes(ndi.binary_dilation(ink, iterations=1))        # closed outlines: solid inside
    alpha = np.maximum(soft, body.astype(float))
    a = np.maximum(alpha, 1e-3)[..., None]
    col = 255.0 - (255.0 - rgb) / a                                             # remove the white the glow sat on
    col = np.where(body[..., None], rgb, col)
    out = np.dstack([np.clip(col, 0, 255), alpha * 255]).astype(np.uint8)
    ys, xs = np.where(out[..., 3] > 6)
    return out[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


if __name__ == '__main__':
    src, x0, y0, x1, y1, dst = sys.argv[1], *map(int, sys.argv[2:6]), sys.argv[6]
    solid_from = float(sys.argv[7]) if len(sys.argv) > 7 else 150.0
    sheet = np.asarray(Image.open(src).convert('RGB'))
    out = soft_cut(sheet[y0:y1, x0:x1], solid_from)
    Image.fromarray(out, 'RGBA').save(dst)
    print(dst, out.shape[1], 'x', out.shape[0])
