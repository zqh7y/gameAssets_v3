"""Stitch two 1:1 screenshots of a 1376x768 (or 768x1376) Gemini image: a = left part, b = shifted by 418."""
import sys
from PIL import Image
a, b, out = sys.argv[1], sys.argv[2], sys.argv[3]
w, h = (1376, 768) if len(sys.argv) < 5 else tuple(map(int, sys.argv[4].split('x')))
A = Image.open(a).convert('RGB'); B = Image.open(b).convert('RGB')
img = Image.new('RGB', (w, h), 'white')
if w > h:   # wide: second shot shifted right by w-958
    img.paste(B.crop((0, 0, 958, h)), (w - 958, 0))
    img.paste(A.crop((0, 0, 958, h)), (0, 0))
else:       # tall: second shot shifted down
    vh = A.height
    img.paste(B.crop((0, 0, w, vh)), (0, h - vh))
    img.paste(A.crop((0, 0, w, vh)), (0, 0))
img.save(out)
print('saved', out, img.size)
