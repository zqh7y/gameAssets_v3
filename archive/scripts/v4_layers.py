import numpy as np
from PIL import Image
from scipy import ndimage as ndi

def load(src):
    im = np.asarray(Image.open(src).convert('RGB')).astype(float)
    H, W, _ = im.shape
    CX0, CW, RY0, RH = -3.05, 59.55, 3.4, 59.6
    cc = np.floor((np.arange(W) - CX0) / CW).astype(int)
    rr = np.floor((np.arange(H) - RY0) / RH).astype(int)
    par = (rr[:, None] + cc[None, :]) % 2
    floor = np.where(par[..., None] == 0, 255.0, 247.0) * np.ones(3)
    diff = np.abs(im - floor).max(-1)
    return im, floor, diff

def classify(im, diff):
    R, G, B = im[..., 0], im[..., 1], im[..., 2]
    obj = ndi.binary_fill_holes(ndi.binary_closing(diff > 14, np.ones((3, 3))))
    brown = obj & (R - B > 35) & (R >= G - 4)
    green = obj & (G - R > 12) & (G > B)
    return obj, brown, green

if __name__ == '__main__':
    import sys
    im, floor, diff = load(sys.argv[1])
    obj, brown, green = classify(im, diff)
    for name, m in (('brown', brown), ('green', green)):
        lab, n = ndi.label(ndi.binary_closing(m, np.ones((7, 7))))
        for i, sl in enumerate(ndi.find_objects(lab), 1):
            a = (lab[sl] == i).sum()
            if a < 300: continue
            print(name, i, 'x', sl[1].start, sl[1].stop, 'y', sl[0].start, sl[0].stop, 'area', a)
