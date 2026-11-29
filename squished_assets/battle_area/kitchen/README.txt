Squished Battler - kitchen battle area (side view)

The side-view battle area Artem picked (option D of 4, like the stages in Legend of Slime): a sunny kitchen counter.
The fruits fight on the open counter at the bottom: fruits come in from the left, ants from the right.

kitchen_area.png       the picture as Gemini drew it and Artem approved it, 1376 x 768
kitchen_animated.gif   the room alive on its own (16 s loop)
kitchen_battle.mp4     preview: the room alive and the cherry holding the counter against ants that pop apart
kitchen_closeup.mp4    preview: close-up of everything that moves (left of the counter above, right below)
layers/                the parts that move, cut from the approved picture (nothing redrawn)

Layers, back to front (x, y = top-left on the 1376 x 768 picture; all in layers/layout.json):
  window_sky.png    x 278, y 0      the sky behind the window glass, without its clouds
  cloud_0.png       big cloud       seen only through the glass: x 278..636, y 0..230
  cloud_1.png       small cloud     (it is further away)
  room_still.png    x 0, y 0        the room with everything that moves taken out; the glass is a transparent hole
  prop_shelf.png        the hanging shelf with its rope, plates, bowls and pot
  prop_bowl.png         the fruit bowl
  prop_jam.png          the jam jar
  prop_shaker_salt.png, prop_shaker_pepper.png
  prop_kettle_lid.png   the kettle's lid (under it, room_still shows the dark opening of the kettle)
  basil.png         x 790, y 255    the basil leaves; they sway around the soil line y 408
  steam_loop.png    48 frames, 24 fps, loop; drawn at the x, y in layout.json, the puffs rise from the kettle's spout
  mote.png          optional sunlit dust: about 26 of these drifting slowly in the window light (x 250..700, y 40..470),
                    each fading between 30% and 70%
  then the fighters, then the effects.
  (room.png is the room with the props still in it, kept for reference.)

How it moves (the preview loops every 16 s; every prop's position, pivot and motion is in layout.json):
  clouds    slide right behind the glass and come back in from the left. The big cloud crosses the glass in 16 s,
            the small one moves fewer pixels per second because it is further away.
  shelf     swings on its rope: turns 0.45 deg back and forth every 4 s about a point far above the picture.
  kettle    the lid rattles with the steam: 3 little hops (5, 3 and 2 px, tilting a little) every 2 s.
  bowl      breathes: 2% taller / 1% narrower and back every 3.2 s, standing on its base.
  jam jar   breathes the same way (3%), and a soft shine slides across it every 4 s.
  salt and pepper rock from side to side (3 deg), out of step, every 1.6 s.
  kettle body and window glass: a soft shine slides across every 8 s.
  basil     each row of the sprite moves sideways: dx = 5 * up^1.6 * sin(2 pi (t / 4 - 0.12 up)),
            up = (408 - y) / 153, between 0 and 1 (0 at the soil, 1 at the top leaf).
  steam     play steam_loop.png on a loop.

Ground: fighters stand on the counter top, y = 668 on the picture.
On a 1080 px wide phone screen the picture is 1080 x 603 (a landscape strip, like the battle strip in Legend of Slime).

Sizes used in the previews (side view): multiply each unit's scale from the units table in CLAUDE.md by 2.62,
and the ants' by 1.31 (half size, as Artem asked for the clips). The armed, shooting and death strips use the same
pixel scale as the walk strips, so the same factor works for all of them.
Death splashes lie flat on the counter here: turn the splash to its random angle first, then squash it to 50% height.
