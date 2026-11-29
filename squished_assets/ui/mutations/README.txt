Squished Battler - enemy mutations (Nov 29 2026)

Artem: "Its really easy to win. Add like skills for the enemies". Every wave the enemies get 1 to 4 mutations, shown
as small icons on the right side of the fight. (A big warning before every wave was tried first; Artem: "Dont show the
alert just show the effects they have in like side of the map so it wont" get in the way. Its ribbon and warning sign
are in squished_assets/unused/ui/mutations_warning/.) All art is from Gemini (gemini/ has the 2 full sheets), flat like
the upgrade icons; no text in it: all text is drawn in code with Lilita One. The web play test (play_test/index.html) shows all of it working; its
CONFIG has every number.

PIECES
  icons/mut_{speedy,shield,split,armor,regen,giant,swarm,dodge,rage,jump,ghost,bomb}.png   one icon per mutation
  mutation_tile.png    317 x 320  the small frame behind each mutation icon on the side
  shield_bubble.png    372 x 368  the bubble around a shielded enemy (its middle is see-through)
  Explosions use squished_assets/anim_export/shoot/fx/explosion.png (14 frames, 24 fps).

THE MUTATIONS (first numbers, Artem can change them)
  tier 1 (from wave 1)
    Speedy   +50% speed (the legs move faster too)
    Shield   a bubble that soaks up extra damage (35% of its health) before the enemy is hurt; it bursts when empty
    Swarm    +60% enemies in the wave, each with 75% health; they come in faster
    Armor    takes 25% less damage; a small helmet floats over its head
  tier 2 (from the 4th wave in a row: floor 1 wave 4)
    Regen    heals 12% of its health per second when it hasn't been hit for 0.8 s (small green hearts float up)
    Dodge    25% of the shots miss it ("MISS")
    Jump     every 1.3-2 s it leaps 150 px forward
    Split    half the wave: when it pops, 3 mini copies (60% size, 20% health each) jump out, one on each road
  tier 3 (from the 8th wave in a row: floor 1 wave 8)
    Giant    20% of the wave: 1.45x bigger, 2.2x health, 0.8x speed, 2x bite, 3x seeds
    Rage     under half health: 1.7x speed, 1.4x bite, it flashes red and an angry face floats over it
    Ghost    fades out for 0.8 s every 2.6 s; the cherry can't see or hit it then
    Bomb     35% of the wave carry a bomb (it floats over their head): it blows up on the cherry for 12% of the
             cherry's health; shot first, it blows up its neighbours instead (60% of its health as damage)
  How many: 1, +1 every 5 waves, +1 every floor, at most 4; wave 10 (the boss wave) gets one more and always Giant.
  Giant, Bomb and Split go to part of the wave (at least 1 enemy); every other mutation goes to every enemy.

ON SCREEN: THE SIDE ICONS (nothing covers the fight)
  This wave's mutations are a column of small icons on the right edge of the fight, under the gems: a 64 px tile
  (mutation_tile) with the icon in it (66% of the tile), centred at x 1026, the first at y 136, 72 px apart (4 at most,
  so they end above the counter). When a wave starts its icons pop in one after another (90 ms apart, back-out ease,
  a little wiggle so the player notices a new one). Tapping an icon shows its name (30 px white) and short line
  (24 px pale yellow #FFE6A0) on a dark pill just left of it for about 1.6 s. The first enemy comes 0.3 s after a
  wave starts.

THE 3 ROADS
  The counter has 3 roads (Artem: "i want the road have 3 roads so the enemies wont go on the same road"): feet on
  y 492 (back, units drawn at 0.9x), 524 (middle, the cherry's line, 1.0x) and 549 (front, 1.08x). Every enemy takes
  one, the next ones go to the other roads (a shuffled bag of the 3), and split minis take one road each. Draw back to
  front. Enemies that reach the cherry on a road where others are already biting stop 20 px further out.
