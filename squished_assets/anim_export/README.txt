Fruits, veggies and ants - animations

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
ant_strong_walk.png | 8 | 455 x 323 | 8
ant_queen_walk.png | 8 | 488 x 330 | 6
ant_small_bite.png | 8 | 321 x 207 | 12
ant_fast_bite.png | 8 | 400 x 244 | 12
ant_strong_bite.png | 8 | 537 x 338 | 12
ant_queen_bite.png | 8 | 564 x 339 | 12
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
