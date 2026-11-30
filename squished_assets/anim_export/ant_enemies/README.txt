The mixed ants Artem kept on Nov 30 (fire ant, wasp ant, butterfly ant), animated from their single approved pictures
(enemies/<name>/<name>.png) by scripts/new_enemy_anim.py ants: no new drawing, only the approved art moved.
ant_enemies.json has every number (frames, fps, frame size, feet, on_screen).

  fire_ant_walk.png        8 frames, loop (24 fps): bobbing body, legs swinging in turn
  fire_ant_bite.png        8 frames at 12 fps: a lunge, the bite lands on frame 4 (index 4)
  wasp_ant_fly.png         8 frames, loop: hovering, its wings beat
  wasp_ant_sting.png       8 frames at 12 fps: darts in, the sting lands on frame 4
  butterfly_ant_fly.png    8 frames, loop (18 fps)
  butterfly_ant_sting.png  8 frames at 12 fps: its attack, lands on frame 4
  <name>_death_0/1.png     22 frames at 24 fps, 2 versions: squash, white flash, pops into pieces that land and fade;
                           start the juice splash on "splash_frame" (the flyers' pieces fall from where they flew)

Multiply by "on_screen" to put them on the main screen. Juice splashes: death_splashes/<name>_splash_0..7.
