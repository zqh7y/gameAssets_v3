Floor-up screen: every time a floor is cleared (after wave 10), the screen goes black and "FLOOR N" slams in, huge,
for about 2 seconds, then the game comes back with the stage line on the new floor. Artem's idea (Nov 2026).
The game should pause the fight while it shows (the next floor's enemies come in as the black fades away).

When: wait 10 frames after wave 10 is cleared (the stage line's last dot fills and its flag starts to flap), then play
it. It takes 60 frames at 24 fps (2.5 s); the text is on screen for about 2 s.

Timeline (frames from its start):
   0-6    the game zooms in 5% and fades to black; a dark cherry-red glow comes up in the middle of the black
   4-9    "FLOOR" slams in from 2.4x size, tilted -6 degrees, down to 1x with a small bounce (back-out ease)
   9      impact: the text shakes (about 2% of the screen height, dying out over ~8 frames), white flash 28%
  10-14   the number slams in from 3x, tilted +12 degrees, down to 1x with a bounce
  14      impact: the cherry juice splash bursts behind the number (death_splashes/cherry_splash_3_anim.png, 14 frames,
          about 2.7x the number's height, random turn, its mass centred on the number), 7 star sparks fly out
          (shoot/fx/hit_spark_0..3.png), a white shock ring grows from the number over 10 frames, a bigger shake
          (3% of the screen height), white flash 40%
  15-48   hold: the number breathes (+-3.5%), small sparkles twinkle around the text, a shine sweeps across FLOOR
          (frames 24-34), dust motes float up (battle_area/kitchen/layers/mote.png)
  48-55   the text grows to 1.12x and fades, the splash fades
  52-60   the black fades away, the game zooms back from 5% to normal

Text (drawn in code, never in an image): Lilita One (ui/stage_banner/fonts). "FLOOR" in warm yellow #FFD45E, the
number in white, both with the game's dark outline #1A1A1A (7.5% of the font size) and a solid 3D edge under it (7% of
the font size; brown #B06822 under FLOOR, cherry red #AA1E30 under the number). Size: the font is 33% of the screen
height or 17% of its width, whichever is smaller; the number is 1.32x bigger; it always fits (floor 100 shrinks).
"FLOOR" and the number sit on one line in the middle of the screen.

Previews: battle_area/kitchen/floor_up.mp4 (whole kitchen) and floor_up_closeup.mp4; the enemies clips have it too.
Made by scripts/floor_up.py: apply(picture, t, floor) draws frame t over any game picture.
