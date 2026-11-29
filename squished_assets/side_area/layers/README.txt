Garden background - animation layers

All layers are 1376 x 768 (16:9) except the clouds. Draw them in this order, back to front:

1. sky.png      the sky with no clouds
2. cloud_0..3   cloud sprites; start positions and sizes are in layout.json (x, y = top-left corner)
3. back.png     hedge, fence, ground, mushroom, stones and leaf; the sky is see-through; the plants are removed
4. plants.png   grass blades, clovers and flowers: the layer that sways
5. front.png    mushroom, stones and leaf again, so swaying blades behind them stay behind them

Clouds: move right. When a cloud's left edge passes the right side of the screen (x > 1376),
put it back at x = -its width. Clouds that sat on the picture edge were completed by mirroring.
The preview GIF moves them at about 100-120 px/s so it can loop in 16 s; in the game 20-40 px/s
looks calmer.

Sway (plants.png only): every pixel moves sideways by
  dx = A * h * wave
  h    = clamp((584 - y) / 350, 0, 1) ^ 1.5      (0 at the ground, 1 at the top of the tallest plants)
  wave = 0.7 * sin(2*pi*t/2.0 - 2*pi*x/700) + 0.3 * sin(2*pi*t/3.2 - 2*pi*x/1100 + 1.3)
  A    = 6 px
with x, y in picture pixels and t in seconds. In Godot this is a small canvas_item shader on the
plants sprite that samples the texture at (x - dx, y). The phase changes with x, so a wind wave
runs across the grass.

garden_animated.gif (one folder up) is a 16-second looping preview made from these layers.
