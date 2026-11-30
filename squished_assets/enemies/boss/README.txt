The 6 mutant ant bosses (approved Nov 30: "yessss"; Artem wanted "ant mutant that stand on its 2 legs", sketchy look kept).
One comes on wave 10 of every floor, in turn: brute (floor 1), warrior, mandible, king, quad, radioactive, then again.

  boss_brute.png        Brute Ant: huge muscles, stands on 2 legs
  boss_warrior.png      Warrior Ant: army helmet and a spear (faster)
  boss_mandible.png     Mandible Lord: giant pincer jaws, glowing red eyes (bites hardest)
  boss_king.png         Ant King: golden crown and red cape (calls 3 small ants every 4 s)
  boss_quad.png         Quad-Arm Mutant: four arms (hits twice as often)
  boss_radioactive.png  Radioactive Ant: glowing green spots (heals all the time)
  gemini/gemini_mutant_ant_bosses_sheet.png   the Gemini sheet they were cut from

poses/ (Nov 30, Artem: "make the boss movements better, let them use their hands, head and everything"): Gemini drew
each boss again in 8 poses (poses/gemini/gemini_<boss>_poses.png, 2 rows x 4, facing right, no text), with the approved
picture as its reference:
  1-4 the walk (a leg lifted, that foot stamped down, the other leg lifted, that foot stamped down)
  5 wind up   6 the strike (fists, spear, jaws, front leg)   7 the head attack (headbutt, ram)   8 the roar
poses/<boss>_pose_1..8.png are those poses cut out, scaled to the approved picture's pixel size and lined up on one
canvas (feet on one row, legs over one point), made by scripts/boss_pose_anim.py, which also makes the strips in
anim_export/bosses/. The mandible's pose 7 lost its glowing red eye, so its head attack uses pose 6.
The radioactive boss has no poses yet (Gemini's image limit ran out on Nov 30); it still uses the strips made from its
single picture by scripts/new_enemy_anim.py bosses.

The rejected ideas (real animals, mixed animals: "this look lame") are in squished_assets/unused/enemies/boss_options/.
