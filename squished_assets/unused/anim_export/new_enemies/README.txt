Squished Battler - the new enemies' animations (Nov 29 2026)

The ladybug, firebug, hedgehog, squirrel and wasp Artem approved, animated from their single Gemini pictures
(squished_assets/enemies/<name>/<name>.png) by scripts/new_enemy_anim.py: nothing is redrawn, the approved art is
moved (the body bobs and tilts, the legs swing, front and back in turn, while the feet stay planted). They face right
like the ants: flip them to go left. Every strip is in the art's own pixels: multiply by "on_screen" in
new_enemies.json to put it on the main screen (that gives the sizes Artem approved: "perfect sizing").

file                       frames   fps   play
<name>_walk.png            8        per enemy (new_enemies.json)   loop (the wasp's is wasp_fly.png: it hovers, wings buzzing)
<name>_bite.png            8        12    the lunge; the bite lands on frame 4 (the wasp's is wasp_sting.png)
<name>_death_0..1.png      22       24    squash and white flash, then it pops into pieces that land and fade
../death_splashes/<name>_splash_0..7(_anim).png   its juice, in its colour (made by scripts/death_splash3.py)

new_enemies.json, per enemy: on_screen (multiply the art by this), height_on_screen (px), the walk and attack strips,
feet_y and center_x (the anchor, the same for walk and bite so nothing jumps), the death strips' center_x, ground_y,
floor_y (the wasp's pieces fall 200 px on screen to the counter) and splash_frame (start the juice splash then).

On screen     ladybug 0.275   firebug 0.256   hedgehog 0.660   squirrel 0.588   wasp 0.316 (it flies 200 px up)
Roles in the play test (first guesses, Artem's call; numbers in play_test/index.html CONFIG):
  ladybug   the tank: slow, tough shell, pushed back less          first shows up on floor 1 wave 2
  firebug   weak but comes in groups of 3                           wave 3
  wasp      flies in, hovers in front of the cherry, stings hard    wave 4
  squirrel  the fast runner                                         wave 5
  hedgehog  tough and slow, pushed back less                        wave 6
After that every wave gets 1 to 4 of them (1, +1 every 3 waves).
