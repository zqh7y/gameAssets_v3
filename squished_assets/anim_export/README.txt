Squished Battler - animations

Dropped (Nov 2026): the strong ant, the queen and the mouse; on Nov 30 the butterfly and the Nov 29 animals (ladybug,
firebug, hedgehog, squirrel, wasp): Artem made every enemy an ant. Their files are in squished_assets/unused/ (same
folders; their notes below are kept for if they come back).
The enemies now (Nov 30): small ant, fast ant, fire ant, wasp ant, butterfly ant (ant_enemies/, README there) and the
6 mutant ant bosses on wave 10 (bosses/, README there).

Each file is one horizontal strip of equal-size frames on a transparent background.
Frame width = image width / frames. Play the frames left to right.

WALK (loop): fruits face the camera and step in place; ants are drawn from the side facing
right (flip horizontally when they walk left); the avocado pit rolls instead of walking.

BITE (ants, loop while eating): crouch, lunge up into the fruit, the mandibles shut on frame 4
(the 5th frame), tear, back to rest.

BITTEN (fruits, 4 still frames = damage states): 0, 1, 2, 3 bites taken out of the left side.
Use them for the fruit's health: 100% / 75% / 50% / 25%. Flip horizontally when the ant
bites from the right.

EATEN (fruits, play once, 32 frames at 12 fps): one ant eating the fruit. Scared and trembling,
a bite with a flinch on frames 4, 12 and 20, then the rest is swallowed (frames 28-30) and
frame 31 is empty. It lines up with 4 loops of an ant's BITE animation started together.
The death splash starts on frame 29 (see DEATH SPLASHES below).

Fruit frames: the fruit stands on a line 30 px above the bottom edge, centred left-right.

file | frames | frame size (px) | fps
cherry_walk.png | 8 | 270 x 366 | 10
grape_walk.png | 8 | 296 x 370 | 10
malina_walk.png | 8 | 312 x 342 | 10
malina_mini_walk.png | 8 | 237 x 258 | 10
tomato_walk.png | 8 | 336 x 372 | 10
potato_walk.png | 8 | 327 x 408 | 10
avocado_walk.png | 8 | 343 x 412 | 10
avocado_pit_roll.png | 12 | 181 x 181 | 15
ant_small_walk.png | 8 | 287 x 225 | 12
ant_fast_walk.png | 8 | 350 x 245 | 18
ant_small_bite.png | 8 | 321 x 207 | 12
ant_fast_bite.png | 8 | 400 x 244 | 12
cherry_bitten.png | 4 | 379 x 366 | still frames
grape_bitten.png | 4 | 419 x 333 | still frames
malina_bitten.png | 4 | 443 x 355 | still frames
malina_mini_bitten.png | 4 | 329 x 259 | still frames
tomato_bitten.png | 4 | 479 x 379 | still frames
potato_bitten.png | 4 | 466 x 417 | still frames
avocado_bitten.png | 4 | 491 x 437 | still frames
avocado_pit_bitten.png | 4 | 303 x 194 | still frames
cherry_eaten.png | 32 | 379 x 366 | 12
grape_eaten.png | 32 | 419 x 333 | 12
malina_eaten.png | 32 | 443 x 355 | 12
malina_mini_eaten.png | 32 | 329 x 259 | 12
tomato_eaten.png | 32 | 479 x 379 | 12
potato_eaten.png | 32 | 466 x 417 | 12
avocado_eaten.png | 32 | 491 x 437 | 12
avocado_pit_eaten.png | 32 | 303 x 194 | 12

DEATH SPLASHES (folder death_splashes): the colour a unit leaves on the floor when it dies.
Smooth round juice splash in the flat brush style: a round middle, chunky rounded fingers (some
with a round drop at the tip), soft waves on the edge, a few drops around it, one flat colour.
Every unit has 8 different splashes, so the floor never repeats the same mark:
  {unit}_splash_{0..7}.png       the finished splash (stays on the floor until the next wave starts, then fades).
  {unit}_splash_{0..7}_anim.png  14-frame strip at 24 fps: a bright pop in the middle, the fingers
                                 shoot out and settle, the drops fly out as teardrops and land,
                                 a small bounce; the last frame is the finished splash.
Every time a unit dies: pick one of its 8 splashes at random, turn it to a random angle (0-360),
mirror it half of the time and scale it 0.9-1.1. That way no two splashes ever look the same.
Draw splashes on the floor layer: under bushes, boxes and every character. Start the animation
when a fruit is almost swallowed (frame 29 of its EATEN strip) or when an ant dies (frame 1 of its death strip), centred on
the spot where it stood, then keep the finished splash on the floor.
Colours: cherry red, grape purple, malina and mini malina pink, tomato orange-red, potato golden
yellow, avocado green, avocado pit brown, all ants dark grey. Small units leave smaller splashes.
Every file is square and the splash is centred in it; sizes differ a little between the 8 shapes.
_preview_all_splashes.png shows them on the dirt floor (made before two ants were dropped).

splash files | frame size of splash 0 / 1 / ... / 7 (px, square; the _anim strip is 14 frames wide)
cherry_splash_0..7.png | 355 / 415 / 362 / 434 / 433 / 416 / 438 / 423
grape_splash_0..7.png | 452 / 369 / 407 / 419 / 375 / 425 / 408 / 403
malina_splash_0..7.png | 426 / 439 / 432 / 417 / 410 / 390 / 379 / 436
malina_mini_splash_0..7.png | 303 / 307 / 273 / 303 / 335 / 306 / 276 / 296
tomato_splash_0..7.png | 457 / 373 / 439 / 475 / 376 / 387 / 469 / 425
potato_splash_0..7.png | 385 / 459 / 491 / 473 / 473 / 480 / 460 / 449
avocado_splash_0..7.png | 501 / 445 / 426 / 371 / 481 / 420 / 475 / 485
avocado_pit_splash_0..7.png | 264 / 243 / 264 / 311 / 271 / 278 / 234 / 256
ant_small_splash_0..7.png | 386 / 401 / 345 / 321 / 405 / 373 / 381 / 345
ant_fast_splash_0..7.png | 379 / 359 / 374 / 370 / 316 / 427 / 383 / 369

SHOOTING (folder shoot): the escaped fruits come back armed. Every fruit has its own gun:
grape M4A1, cherry AK-47, malina shotgun, mini malina pistol, tomato Uzi, potato RPG, avocado sniper rifle.
Per fruit there are three strips and one data file:
  {fruit}_{gun}_idle.png   holding the gun, standing (1 frame)
  {fruit}_{gun}_walk.png   walking with the gun (8 frames, 10 fps, loop; the free arm of one-hand guns swings)
  {fruit}_{gun}_shoot.png  firing (24 fps). Frame 0 is the shot: the muzzle flash is drawn in, the gun kicks back
                           and its muzzle jumps up, then it springs back to rest on the last frame.
  {fruit}_{gun}.json       frame size, ground line, and for every frame of every strip the muzzle point, the barrel
                           angle and (for guns with shells) the shell ejection point; plus which frame spawns what.
All three strips of a fruit have the same frame size; the fruit stands on the line 30 px above the bottom and its body
is centred left-right (the gun sticks out to the right, so there is empty space on the left).

How each gun fires (24 fps):
  M4A1, AK-47 (6 frames) and Uzi (4 frames): automatic. The strip holds 2 shots; loop it while firing
    (M4A1/AK-47 = 8 shots per second, Uzi = 12). A smaller flash lingers on the frame after each shot.
  Pistol (7 frames): one snappy shot, the pistol flips up and settles.
  Shotgun (17 frames): a big kick, then the malina pumps it: the front hand pulls the pump back (a red shell flies out
    on frame 10) and pushes it forward again.
  Sniper (23 frames): a big kick, then the trigger hand works the bolt: up, back (the brass case flies out on
    frame 15), forward, down, back on the grip.
  RPG (23 frames): the rocket leaves the tube on frame 0 with a back-blast out of the rear (frames 0-2). The front hand
    then takes a new rocket from below, lifts it to the tube and pushes it in.
Every hand stays on its grip in every frame and no arm is ever longer than the real arm (checked on every frame).

What to spawn (the "events" list in the JSON, by frame of the shoot strip):
  bullet: fx/{gun}_bullet.png from the muzzle point, along the barrel angle (or straight at the target); its tip is
          the right edge of the sprite. Speed in the JSON.
  pellets (shotgun): 6 x fx/shotgun_pellet.png, spread +-7 degrees, one blast counts as one hit.
  rocket (RPG): fx/rpg_rocket.png (4 frames, flame flicker, 24 fps), speeds up after launch, puffs of smoke behind it;
          on impact play fx/explosion.png (14 frames, 24 fps).
  smoke: fx/{gun}_smoke.png at the muzzle, grows from 33% to 100%, drifts up and forward, fades in 0.8 s.
  shell: fx/{gun}_shell.png from the eject point: starts with the velocity in the JSON (plus the random part), falls
          with gravity, spins, bounces once on the floor (ground line +-12 px), lies flat; fade it after 1.5 s.
Hits on ants: fx/hit_spark_0..3.png (5 frames, 24 fps) at the hit point, the ant flashes white for 1 frame and is
pushed back a little. When an ant dies it pops apart: see ANT DEATH below. Missed bullets that hit the floor:
fx/ground_dust_0..2.png.
The fx files are drawn at the same pixel scale as each fruit's art: use the unit's scale for them too.
Facing left: flip the frames horizontally; points become x' = frame width - x, angle' = 180 - angle.
Muzzle flashes are also there on their own (fx/{gun}_flash.png) if the game wants to draw them itself.
Previews: squished_assets/shoot/*.gif (each fruit shooting ants, a close-up of the recoil, and all seven together).

file | frames | frame size (px) | fps | play
grape_m4a1_shoot.png | 6 | 502 x 330 | 24 | loop while firing
grape_m4a1_walk.png | 8 | 502 x 330 | 10 | loop
grape_m4a1_idle.png | 1 | 502 x 330 | - | still
cherry_ak47_shoot.png | 6 | 462 x 329 | 24 | loop while firing
cherry_ak47_walk.png | 8 | 462 x 329 | 10 | loop
cherry_ak47_idle.png | 1 | 462 x 329 | - | still
malina_shotgun_shoot.png | 17 | 560 x 309 | 24 | once per shot
malina_shotgun_walk.png | 8 | 560 x 309 | 10 | loop
malina_shotgun_idle.png | 1 | 560 x 309 | - | still
malina_mini_pistol_shoot.png | 7 | 334 x 227 | 24 | once per shot
malina_mini_pistol_walk.png | 8 | 334 x 227 | 10 | loop
malina_mini_pistol_idle.png | 1 | 334 x 227 | - | still
tomato_uzi_shoot.png | 4 | 612 x 331 | 24 | loop while firing
tomato_uzi_walk.png | 8 | 612 x 331 | 10 | loop
tomato_uzi_idle.png | 1 | 612 x 331 | - | still
potato_rpg_shoot.png | 23 | 658 x 372 | 24 | once per shot
potato_rpg_walk.png | 8 | 658 x 372 | 10 | loop
potato_rpg_idle.png | 1 | 658 x 372 | - | still
avocado_sniper_shoot.png | 23 | 838 x 376 | 24 | once per shot
avocado_sniper_walk.png | 8 | 838 x 376 | 10 | loop
avocado_sniper_idle.png | 1 | 838 x 376 | - | still

ANT DEATH (folder ant_death): how an ant dies when it is shot. It pops apart.
Frame 0: the ant squashed by the last hit. Frame 1: a big white poof hides it. Then its head (X eyes), body parts and
legs fly out of the poof, spinning, with juice drops; they bounce once on the floor and fade. The last frame is
empty. Every ant type has its own pieces (drawn in Gemini from that ant) and 4 different
pops: pick one at random each time and mirror it half the time.
The strips face right like the other ant strips and use the same pixel scale (use the ant's unit scale). Put the
strip so its "ant centre x" and ground line land where the ant stood. Start the ant's juice splash on frame 1.
ant_death.json has the same numbers for code.

file | frames | frame size (px) | fps | where the ant stood
ant_small_death_0..3.png | 22 | 698 x 293 | 24 | ground 224, ant centre x 349
ant_fast_death_0..3.png | 22 | 866 x 354 | 24 | ground 265, ant centre x 433

NEW ENEMIES: MOUSE (DROPPED Nov 29) AND BUTTERFLY (DROPPED Nov 30), made from their Gemini parts. Their files are in
squished_assets/unused/ (same folders; the butterfly's pop-apart numbers in unused/anim_export/ant_death/).
Both face right like the ants: flip the frames to go left (points become x' = frame width - x).
Suggested rules, not tested yet: the mouse grabs a fruit in its mouth and runs back with it; shooting it makes it
drop the fruit. The butterfly flies over boxes, bushes and water, zig-zags, lands on a fruit and drinks its juice.
Previews: battle_area/kitchen/kitchen_enemies.mp4 (whole kitchen) and kitchen_enemies_closeup.mp4.

file | frames | frame size (px) | fps | play
mouse_run.png | 8 | 622 x 304 | 16 | loop
mouse_grab.png | 8 | 622 x 304 | 16 | once: it lunges and bites on frame 3, then lifts its head
mouse_carry.png | 8 | 622 x 304 | 14 | loop: running with the fruit in its mouth
butterfly_fly.png | 8 | 416 x 414 | 18 | loop
butterfly_drink.png | 12 | 416 x 414 | 12 | loop: sitting on a fruit, leaning in, the tongue pumping

Mouse: the slim one Artem picked (the round first mouse is in squished_assets/unused/enemies/mouse_v1).
Unit scale 0.160: a baby mouse, its body 2.5x as long as a small ant's (with the ants at half size, as in every
clip), 1.2 x 0.7 tiles, the tail not counted. Its feet stand on y 276 of the frame.
mouse.json has the mouth point of every frame of every strip. Hold the stolen fruit there: the fruit's centre goes
0.85 x its radius in front of the mouth and 0.5 x its radius above it, drawn behind the mouse, swinging a few degrees.
Show the fruit's eaten frame 0 (scared face) while it is carried. To turn round with it, squash the mouse to 30 %
width, flip it and widen it again over 8 frames, keeping the mouth where it is.
Butterfly: unit scale 0.181 (0.9 tiles). Its shadow on the floor gets smaller and lighter the higher it flies.
On a fruit: put the drink strip so its perch point (172, 348) (the tip of its body) and its tongue tip (300, 356)
both touch the top of the fruit, one each side of the middle. It lands upright: in the preview it leans in over the
first 5 frames (the lean is drawn into the drink strip, so draw them turned back 16 degrees at first).

Deaths (folder ant_death, same as the ants: 4 pops each, 22 frames at 24 fps, juice splash from frame 1):
mouse_death_0..3.png | 22 | 898 x 482 | 24 | ground 372, centre x 449
butterfly_death_0..3.png | 22 | 620 x 775 | 24 | shot in the air: it was at y 379, the pieces fall to y 665,
the two wing pairs float down slowly like leaves. Start its splash when the pieces land (about frame 7).
Splashes (folder death_splashes): mouse_splash_0..7 (grey-mauve) and butterfly_splash_0..7 (grey), with _anim strips.

NEW ENEMIES (Nov 29): ladybug, firebug, hedgehog, squirrel, wasp. DROPPED Nov 30 ("no ladybug no hedgehot no squarel";
all enemies are ants now): their strips, json and splashes are in squished_assets/unused/anim_export/.

ANTS (Nov 30): the fire ant, wasp ant and butterfly ant: walk or fly, bite or sting, 2 deaths each, in ant_enemies/
(README.txt and ant_enemies.json there), made by scripts/new_enemy_anim.py ants. Splashes in death_splashes.

BOSSES (Nov 30): the 6 mutant ant bosses: walk, attack, attack2, roar and 2 deaths each, in bosses/ (README.txt and
bosses.json there), made from Gemini's 8 poses per boss by scripts/boss_pose_anim.py (the radioactive boss: from its
single picture by new_enemy_anim.py bosses, until its poses are drawn). Splashes in death_splashes.

THE CHERRY'S GUNS (Nov 30): a stronger gun every 5 floors: AK-47 (floor 1), M4A1 (6), shotgun (11), sniper (16).
shoot/cherry_m4a1_*, cherry_shotgun_*, cherry_sniper_* are made like the strips above, by
python3 -c "import rig_fruit_shoot as R; R.export('cherry', 'm4a1')" (and 'shotgun', 'sniper'), with the gun's own fx.
The cherry with an Uzi looked broken, so it is not used (squished_assets/unused/anim_export/shoot/).
