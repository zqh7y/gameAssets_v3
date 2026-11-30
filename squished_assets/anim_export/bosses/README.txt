The 6 mutant ant bosses' strips. bosses.json has every number: frame size, feet_y, center_x (the anchor: every strip of
a boss has the same canvas, so switching strips never jumps), fps, the hit frame, on_screen (multiply by it for the main
screen; it is the same factor for every strip of a boss).

Made from Gemini's 8 poses per boss (enemies/boss/poses/, Nov 30) by scripts/boss_pose_anim.py ("poses": true):
  <boss>_walk.png     8 frames, loop, 7 fps: poses 1 1 2 2 3 3 4 4; the body rises on the lifted leg and squashes on
                      the stamp. "stomp_frames" [2, 6]: shake the screen and puff dust there
  <boss>_attack.png   8 frames, 10 fps: wind up (pose 5), the strike (pose 6) lands on frame 4, back to standing
  <boss>_attack2.png  8 frames, 10 fps: a crouch, the head attack (pose 7) lands on frame 4. The game plays attack and
                      attack2 in turn while the boss fights
  <boss>_roar.png     8 frames, loop, 12 fps: the roar (pose 8), shaking. When it walks in (it stops to roar)
  <boss>_death_0/1    22 frames at 24 fps, from the approved picture (as before)
  boss_poses_preview.png   every pose strip of every boss in one picture

The radioactive boss has no poses yet (Gemini's image limit ran out on Nov 30): its strips (walk, bite, death) are still
made from its single picture by scripts/new_enemy_anim.py bosses; run boss_pose_anim.py boss_radioactive once
enemies/boss/poses/gemini/gemini_boss_radioactive_poses.png exists.
Juice splashes: death_splashes/<boss>_splash_0..7.
