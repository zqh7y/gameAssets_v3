Squished Battler - animations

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

DEATH SPLASHES (folder death_splashes): the colour a unit leaves on the floor when it dies.
Smooth round juice splash in the flat brush style: a round middle, chunky rounded fingers (some
with a round drop at the tip), soft waves on the edge, a few drops around it, one flat colour.
Every unit has 8 different splashes, so the floor never repeats the same mark:
  {unit}_splash_{0..7}.png       the finished splash (stays on the floor).
  {unit}_splash_{0..7}_anim.png  14-frame strip at 24 fps: a bright pop in the middle, the fingers
                                 shoot out and settle, the drops fly out as teardrops and land,
                                 a small bounce; the last frame is the finished splash.
Every time a unit dies: pick one of its 8 splashes at random, turn it to a random angle (0-360),
mirror it half of the time and scale it 0.9-1.1. That way no two splashes ever look the same.
Draw splashes on the floor layer: under bushes, boxes and every character. Start the animation
when a fruit is almost swallowed (frame 29 of its EATEN strip) or when an ant dies, centred on
the spot where it stood, then keep the finished splash on the floor.
Colours: cherry red, grape purple, malina and mini malina pink, tomato orange-red, potato golden
yellow, avocado green, avocado pit brown, all ants dark grey. Small units leave smaller splashes.
Every file is square and the splash is centred in it; sizes differ a little between the 8 shapes.
_preview_all_splashes.png shows all 96 on the dirt floor.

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
ant_strong_splash_0..7.png | 497 / 473 / 459 / 354 / 500 / 534 / 502 / 448
ant_queen_splash_0..7.png | 511 / 591 / 534 / 495 / 515 / 486 / 485 / 466
