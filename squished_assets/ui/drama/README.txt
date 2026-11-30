The boss fight's drama and the alerts (Nov 30). Artem asked: "make the boss movements better", "make the alerts of new
wave, boss alerts etc better styles and cool", "make the combo section look better", "make the effects on the boss wave
cooler ... dramatic", "make the hp bar of boss look better".

All pieces are Gemini art (gemini/gemini_drama_pieces_sheet.png, the same flat cartoon style as the upgrade section),
cut out by scripts/cut_sheet.py (GROUP=22) and named by scripts/drama_pieces.py. No text in any picture: every word is
added in code with Lilita One.

  boss_bar_frame.png   the boss health bar: spiked dark metal frame with gold trim. Its long bar and the round medallion
                       on its left are see-through: the game draws the health fill and the boss's face behind the frame.
                       drama.json gives the medallion (cx, cy, r) and the bar's hole (x, y, w, h) in this picture's px.
  warning_band.png     red and black hazard stripes. drama.json: "period" is one stripe repeat in px, "cap" the rounded
                       end. scripts/web_play_export.py makes a long band from it (the ends + the repeat), so it can
                       cover the screen and the stripes can run.
  warning_plate.png    the red WARNING plate (the word BOSS goes in the middle, WARNING over it, the boss's name under it)
  sunburst.png         a golden sunburst; turns slowly behind the winged banner
  combo_badge.png      the combo counter: a slanted orange badge with speed lines ("x12" and COMBO go on its yellow part)
  winged_banner.png    the gold banner with white wings and a star: WAVE CLEAR!, FLOOR CLEAR!, BOSS DOWN!
  boss_faces.json      where each boss's face is in its approved picture (enemies/boss/<boss>.png), for the medallion
                       (the four-armed boss shows its head and raised arms: its face has no eyes in the picture)

How the play test uses them (play_test/index.html, numbers in CONFIG.bossFx):
- A new wave: its number sweeps across on the ribbon (ui/effects/ribbon.png) with speed lines, 1.25 s, after any
  WAVE CLEAR! banner is gone. The boss wave says BOSS WAVE!.
- When the boss is next to come: WARNING for 2.4 s: the fight goes dark with a red alarm pulse, two striped bands slide
  in from the sides (stripes running), the plate slams down (a boom), sirens twice.
- While a boss is in the kitchen the background is 32% darker (the fighters stay bright) with dark edges.
- The boss stomps in (shake and dust from anim_export/shoot/fx/ground_dust_*.png on its stomp frames), stops 170 px in
  from the right edge (out of the cherry's reach) and roars 1.4 s: shockwave rings, a big shake, a small zoom-in, and
  its health bar drops in from the top.
- The bar: dark inside, the damage just done in pale yellow (it drains away after 0.35 s), the health in red, notches
  every 10%, the boss's name on the left and the % left on the right. A hit shakes it and flashes the face white.
- Under 35% health the boss is furious (only a look): red tint, a red ring and flash, a roar, the bar and face pulse red.
- The boss dies: a white flash, rings, sparkles, the zoom-in, slow motion, BOSS DOWN! on the winged banner and the
  turning sunburst; the empty bar falls away; NEW FRIEND! pops up 1.9 s later.
- The combo badge (from 3 kills in a row): "x12", COMBO, and a fuse under it that runs down; it pops on every kill,
  glows orange from x10 and red-hot with embers from x20, and slides out to the left when the streak ends.
