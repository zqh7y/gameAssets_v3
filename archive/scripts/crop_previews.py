import sys, os
from PIL import Image

src_dir, out_dir = sys.argv[1], sys.argv[2]
items = {
  "01_cherry_small_ant": "1795747051524-ubbq69-8e30d67e",
  "02_box_bush_approved": "1795747051524-h38az0-0fa1bab8",
  "03_raspberry_mini": "1795747051524-oswnuy-26bb1226",
  "04_avocado_pit": "1795747020844-a2pq7q-79b8c9c1",
  "05_grape_tomato": "1795747020844-b4qi56-c4880a05",
  "06_potato_fast_ant": "1795747020844-ee8y4g-53db63d7",
  "07_strong_ant_queen": "1795747030299-4cleam-27a716a8",
  "08_ak_kit": "1795747030299-jsgqom-43ab0719",
  "09_bush_box_tiles": "1795747030299-essq49-9b9a14cf",
  "10_map_concept": "1795746984785-rbyvbn-927edfda",
  "11_effect_shapes_black": "1795746993052-e89q3n-8bc82682",
  "12_effects_colored": "1795746993053-p3uwyu-4d44dc11",
  "13_fruit_bits": "1795747002816-k7km26-3fc3ab4f",
  "14_cards": "1795747002816-yn2mpa-0cc99c57",
  "15_hud_kit": "1795747002816-mgx3qy-3780f794",
}
files = os.listdir(src_dir)
for name, key in items.items():
    match = [f for f in files if key in f]
    if not match:
        print("MISSING", name); continue
    im = Image.open(os.path.join(src_dir, match[0])).convert("RGB")
    W, H = im.size
    if name == "10_map_concept":
        nw, nh = 768, 1376
    else:
        nw, nh = 1376, 768
    s = min(W / nw, H / nh)
    dw, dh = round(nw * s), round(nh * s)
    x0, y0 = (W - dw) // 2, (H - dh) // 2
    crop = im.crop((x0 + 1, y0 + 1, x0 + dw - 1, y0 + dh - 1))
    crop.save(os.path.join(out_dir, name + ".png"), optimize=True)
    print(name, im.size, "->", crop.size)
