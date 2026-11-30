# Squished Battler – notes for Claude Code

Squished Battler is a portrait 9:16 game for Android / Google Play: cute fruits and veggies against the ants (black
ants, mixed ants and mutant ant bosses) that want to eat them; every kill leaves juice on the floor.
Since late Nov 2026 the main screen is an idle game laid out like Legend of Slime: the fight on top (a cherry with
an AK-47 holds a kitchen counter against endless waves of enemies) and upgrades at the bottom.
This repo holds all the art made so far and the Python tools that built it. The game itself is not coded yet; a quick
web play test (`play_test/index.html`, made so Artem could try the feel) shows how it should play, with every number.

## Working with Artem

- Artem (GitHub `zqh7y`) owns the game and builds everything with AI. He doesn't write code himself, so keep
  explanations short and simple, and give him things he can run or look at. He may write in English or Russian.
- Every rule below is his decision. Ask him before changing rules, units, the map or the look.
- Art comes from Gemini, code comes from you. Use the images in this repo as they are: don't redraw, restyle
  or recolour approved art. If an asset is missing, say which one instead of inventing a new style.
- Keep all gameplay numbers (speeds, HP, damage, prices, chances) in one config file so they're easy to tune.
- Git: Artem is the only author. Don't add Co-Authored-By or other AI lines to commits.

## The main screen (current direction)

Portrait 1080 x 1920. Look at `squished_assets/ui/main_screen/main_screen_mockup.png` first; its README.txt and
layout.json give every piece, size, position, text style and how it behaves.

- **Top 558 px, the fight:** the whole kitchen (`squished_assets/battle_area/kitchen`, its README tells how the
  room moves) scaled 0.785 to fit the width, cut just under the counter top. The cherry stands on the left (x 150,
  feet on y 524) and shoots to the right; enemies come in from the right edge and walk at it (Artem wanted them
  far apart, so the fight is wide and low).
- **Over the fight:** only the seeds (with what they earn per second: "973 - 12/sec") and the sugar cubes at the
  top, small, the DPS box between them (Artem's pick: "DPS 62 / 85", the cherry's DPS / the DPS this wave needs; the
  first number is red while it's below) and the stage line under them (map name, floor-wave and 10 wave dots). No power
  score, menu button, quest note or side tab (Artem removed them). No health bars over enemies (Artem), except the
  boss's bar at the top of the fight; when the cherry's health is low the fight's edges glow red.
- **The skill band (y 558-698):** one brown colour, with 6 skill slots: Grenade, Rapid Fire, Freeze, Juice Rain, Heal,
  Seed Rush, one unlocking every floor or so (`squished_assets/ui/skills/README.txt`). No AUTO button (Artem: "its useless").
- **The 3 roads:** enemies walk in on 3 roads across the counter (feet on y 492, 524, 549), spread so they don't all
  walk the same road (Artem's ask). Draw back to front. Every enemy is the same size on all of them.
- **Mutations:** every wave the enemies get exactly 1 mutation (Artem; Speedy, Swarm, Armor, Regen, Dodge, Jump, Split
  into 3, Rage, Ghost, Bomb; Shield and Giant were removed), shown only as a small icon on the right side of the fight
  (tap it for its name); no warning over the fight (Artem: it gets in the way). Rules, numbers and art:
  `squished_assets/ui/mutations/README.txt`. The boss gets it too, except Swarm, Bomb and Split.
- **Waves and floors:** 10 waves per floor, floors never end. The stage line: `squished_assets/ui/stage_banner/README.txt`.
  After wave 10 the floor-up screen plays (black screen, FLOOR N slams in): `squished_assets/ui/floor_up/README.txt`.
- **Bosses (Nov 30):** wave 10 of every floor has one of 6 mutant ant bosses, in turn (Artem: "ant mutant that stand on
  its 2 legs"; approved "yessss", sketchy look kept): Brute Ant, Warrior Ant, Mandible Lord, Ant King (calls small
  ants), Quad-Arm Mutant (hits twice as often), Radioactive Ant (heals itself). Art: `squished_assets/enemies/boss/`;
  Gemini drew each in 8 poses (walk, wind up, strike, head attack, roar: Artem wanted them to "use their hands, head and
  everything"). The fight around it is dramatic (Artem's ask): a WARNING, the kitchen goes dark, heavy steps shake the
  screen, it stops and roars, a spiked health bar with its face, a furious look under 35%, a big death and BOSS DOWN!:
  `squished_assets/ui/drama/README.txt`. A boss drops sugar cubes and gives a fruit friend.
- **The feel (Nov 30, Artem: "do everything except the 7"):** sounds (made in code in the play test for now), the combo
  badge for kill streaks and DOUBLE!/TRIPLE!, each new wave's number sweeping across, WAVE CLEAR! with bonus seeds,
  PERFECT! (no hit taken: x2), slow motion on a wave's last kill, a milestone every 10 upgrade levels (gold flash and
  star), seeds earned while away (half the seeds per second, up to 8 hours). No golden enemy (that was the 7th idea).
- **Bottom (y 692 to the end), the upgrades:** a wooden tray with 6 upgrade cards (Damage, Health, Health Regen,
  Fire Rate, Crit Chance, Crit Damage), each with its flat cartoon icon (thick outline, no circle behind it), level, name, value and a
  green Upgrade button showing its price in seeds (grey when you can't pay). No tab bar (Artem: "no nav bar at all").
- **Money:** seeds, the common money, dropped by popped enemies (ants carry seeds; Artem: "its very logical"; icon: a
  seed with a little green sprout); sugar cubes ("gems") are the rare
  money (icon: a pink sugar crystal). Bosses give them (3, +1 per floor); nothing spends them yet (Artem decides).
- **The hero:** the cherry, with a stronger gun every 5 floors (AK-47, M4A1 from floor 6, shotgun 11, sniper 16).
  Fruit friends: one more for every boss beaten (grape M4A1, malina shotgun, tomato Uzi, potato RPG, avocado sniper),
  standing on the back of the counter and shooting by themselves.
- **Enemies (Nov 30: every enemy is an ant, Artem: "Yes, all ants", clean style like our ants):** small ant, fast ant,
  fire ant (groups of 3), wasp ant (flies 200 px up, hovers in front of the cherry, stings hard) and butterfly ant
  (flies higher, tougher), plus the bosses. Every kind that is in is equally likely in a wave. Roles and numbers are
  first guesses in the play test's CONFIG (Artem's call). Art: `squished_assets/enemies/<name>/` (README in
  `enemies/ant_mix/`), animations: `anim_export/ant_enemies/`. Dropped: the strong ant, the queen, the mouse (Nov 29),
  the butterfly and the Nov 29 animals (ladybug, firebug, wasp, squirrel, hedgehog: "no ladybug no hedgehot no
  squarel"); their files are in `squished_assets/unused/` (same folders), so they can come back.
- **Kills:** every shot enemy pops apart (`anim_export/ant_death/` for the small and fast ants, the death strips in
  `anim_export/ant_enemies/` and `anim_export/bosses/` for the others) and leaves a juice splash
  lying flat on the counter (turn it to a random angle, then squash it to 50% height). Every new wave the splashes fade
  away (Artem: a clean floor every wave).

### Units on the main screen

"Scale" is the unit's size factor from the earlier arena (tile 59.55 px). On the main screen multiply the art by
the unit's scale x 2.060 (the ants x 1.030: Artem wants them at half size). The same factor works for every strip
of that unit (walk, shoot, bite, death). An enemy is always this size: no road, mutation or split makes it bigger or
smaller (Artem).

| Unit | What it does here | Scale | On screen |
| --- | --- | --- | --- |
| Cherry with AK-47 | The hero: stands still and shoots (strips in `anim_export/shoot/`, cherry_ak47_*) | 0.221 | 0.455 |
| Small Ant | Basic swarm unit; bites when it reaches the cherry | 0.260 | 0.268 |
| Fast Ant | Quick but weak | 0.220 | 0.227 |
| Fire Ant | Weak, comes in groups of 3 (strips in `anim_export/ant_enemies/`, its own art scale) | - | 0.3085 |
| Wasp Ant | Flies 200 px up, hovers in front of the cherry and stings hard (fly, sting) | - | 0.3117 |
| Butterfly Ant | Flies higher (235 px), tougher (fly, sting) | - | 0.3509 |
| The 6 bosses | Wave 10: walk with heavy steps, roar, strike and head attack (strips in `anim_export/bosses/`) | - | 0.59-0.62 (bosses.json) |
| Fruit friends | Grape M4A1, malina shotgun, tomato Uzi, potato RPG, avocado sniper, on the back of the counter (`anim_export/shoot/`) | 0.200, 0.238, 0.221, 0.202, 0.217 | scale x 2.060 |

## Look

- Minimal, chunky and cute: thick black hand-drawn outlines (#1A1A1A), flat colours, a few shading strokes.
- Characters are seen straight-on from the side. Fruits have 2 dot eyes and thin stick legs; they get a scared
  face while being eaten. Ants are black with white dot eyes. Enemies are drawn facing right: flip them to go left.
- The small and fast ants are black, grey and white. Every enemy is an ant now (Nov 30); the mixed ants can be
  colourful with Artem's 3-colour law: one bright colour plus black and white (the fire ant: red). They must be cute:
  Artem rejected realistic beetles ("disgusting") and made-up ones ("not even real"). The bosses are mutant ants in a
  sketchier style, which Artem kept; real or mixed animals as bosses were rejected ("this look lame").
- Armed fruits hold their gun with stick arms drawn like their legs; the face stays visible.
- UI: kitchen theme (warm wood, cream paper, green buttons), all from Gemini. The upgrade section is
  flat cartoon like its icons (thick dark outlines, flat colours, one shade and one small shine).
- No text inside images: all text is added in code with Lilita One
  (`squished_assets/ui/stage_banner/fonts/lilita-one-latin-400-normal.woff`).
- Juice splashes stay on the floor until the next wave starts (then they fade).

## Animations

`squished_assets/anim_export/README.txt` has every file with its frame count, frame size and fps (sections for
walking, biting, shooting, ant death, the ants and the bosses). In short:

- Each file is one horizontal strip of equal frames: frame width = image width / frames, play left to right.
- **Shoot** (`anim_export/shoot/`): idle, walk and shoot strips per armed fruit, a JSON per frame (muzzle point,
  angle, shell eject point) and `fx/` (bullets, shells, smoke, muzzle flash, hit sparks).
- **Walk** (loop): ants 8 frames at 12 fps (small) and 18 (fast).
- **Bite** (ants, loop while eating): 8 frames at 12 fps; the mandibles shut on the 5th frame.
- **Pop apart** (`anim_export/ant_death/`, ant_death.json): 4 versions per enemy, 22 frames at 24 fps; start the
  juice splash on frame 1.
- **The mixed ants** (`anim_export/ant_enemies/`, ant_enemies.json, README): walk or fly 8 frames (loop), bite or sting
  8 at 12 fps (hit on frame 4), death 22 at 24 fps (2 versions), made from the approved pictures by
  `scripts/new_enemy_anim.py ants`.
- **Bosses** (`anim_export/bosses/`, bosses.json, README): walk (8, loop, stomp frames 2 and 6), attack and attack2
  (8 at 10 fps, hit on frame 4, played in turn), roar (8, loop), death (22 at 24 fps, 2 versions); all strips of a boss
  share one canvas and anchor. Made from Gemini's poses by `scripts/boss_pose_anim.py` (the radioactive boss from its
  single picture until its poses are drawn).
- Older fruit strips (walk, bitten, eaten) are there too, for the earlier arena.

## Death splashes

`squished_assets/anim_export/death_splashes/` (same files in `squished_assets/marks/`):

- 8 shapes per unit: `{unit}_splash_{0..7}.png` (the finished splash) and `{unit}_splash_{0..7}_anim.png`
  (14-frame pop at 24 fps; the last frame is the finished splash). Files are square and the splash is centred.
- Every death: pick one of the 8 at random, turn it to a random angle, mirror it half the time, scale 0.9-1.1.
- Draw it on the floor layer, under the characters. It uses the same pixel scale as the character art.
- When the next wave starts, fade every splash out (0.5 s).

## Tech plan

- Godot 4 with GDScript, written entirely by Claude Code, for Android and Google Play, portrait 1080 x 1920.
- First version: the main screen as the play test has it (the fight, waves and floors, bosses, the stage line, the
  floor-up screen, the upgrades, the skills, the fruit friends and guns, the seeds and sugar cubes):
  `prompts/main_screen_prompt.md`.
- Feel: screen shake, hit-stop and squishy, satisfying kills, the boss fight's drama. Real sounds come later.

## What's missing

- Other screens (guns, fruit friends, skills, areas, shop; there is no tab bar to reach them for now) and what
  sugar cubes buy.
- The radioactive boss's 8 poses (Gemini's image limit ran out on Nov 30).
- Real sounds and music (Artem said yes to Gemini music; every download needs his OK first).

## Earlier design: the top-down arena (on hold)

Before the main screen, the game was planned as a top-down auto-battler. It is on hold, not part of the main screen;
ask Artem before using any of it. In short:

- The player played the fruits and veggies, a smart bot the ants; battles were automatic and the player drafted
  cards between rounds (3 picks of 1 of 3 cards, the loser 4; "+N" adds units, "xN" multiplies them).
- Fruits started in the bottom rows and escaped off the top edge; ants came in at the top. A round ended when every
  fruit was eaten or escaped, 40 s max; fruits won with 10% escaped. 3 hearts each, 5 rounds at most. Fruits that
  escaped came back next round with an AK-47, the only way ants died.
- Units: Grape (bunch of 5, fast and weak, 0.200), Cherry (the tank, 0.221), Malina (splits into 3 mini malinas,
  0.238; mini 0.309), Tomato (slippery puddle, 0.221), Potato (puddle that lures ants, 0.202), Avocado (its pit
  rolls on, 0.217; pit 0.462), plus the ants. Sizes in tiles of the 18 x 32 map.
- The map: layout 8, 18 x 32 tiles, 1072 x 1907 px (`squished_assets/map_layout8/`: image, plan, layout8.txt grid,
  map_layout8_grid.json, layout8_holes.json). Tiles: `.` floor, `#` box (a wall; nothing breaks it now that the
  strong ant is gone), `g` bush (hides fruits), `w` water, `b` bridge, `h` ant hole (ants teleport to the linked
  hole). `scripts/map_engine.py <layout.txt> <out.png>` rebuilds a map. Older layouts are in `map_v3/` and
  `map_layout2` to `map_layout7`.
- Missing for it: effect animations (malina split, pit pop, puddles, ant hole teleport, dust, escape sparkle, bush
  leaves) and separate box and bush sprites.

## Where things are

| Path | Contents |
| --- | --- |
| `squished_assets/ui/main_screen/` | The main screen: mockup, README, layout.json, and every UI piece (panels, buttons, icons) |
| `squished_assets/ui/stage_banner/` | The stage line (Gemini art in gemini/line), the font, README |
| `squished_assets/ui/floor_up/` | The floor-up screen's timeline (README) |
| `squished_assets/ui/mutations/` | Enemy mutation icons, the tile behind them, README with every rule |
| `squished_assets/ui/drama/` | The boss bar, WARNING band and plate, sunburst, combo badge, winged banner; boss faces; README with how the boss fight and alerts play |
| `squished_assets/ui/skills/`, `ui/effects/` | The 6 skill icons; the effect pieces (ribbon, burst, popup panel, sparkles, juice drop, ice, star, moon) |
| `play_test/` | The web play test (index.html; its CONFIG has every number). `scripts/web_play_export.py` makes its assets/ |
| `squished_assets/battle_area/kitchen/` | The kitchen: layers that move, layout.json, README, preview videos |
| `squished_assets/anim_export/` | Game-ready strips (walk, bite, shoot, pop apart; ant_enemies/, bosses/) and death splashes, with README.txt |
| `squished_assets/enemies/` | The mixed ants (fire_ant, wasp_ant, butterfly_ant; ant_mix/ has their Gemini sheet) and the 6 bosses (boss/, with poses/) |
| `squished_assets/weapons/`, `shoot/` | Gun parts, shooting effects, preview GIFs and videos |
| `squished_assets/anim/`, `cutouts/`, `parts/`, `fullres/` | Work files, cut-out characters and parts, full-size Gemini sheets |
| `squished_assets/unused/` | Things Artem dropped (strong ant, queen, the mouse (both versions), earlier UI tries, the first main screen's tab bar, quest note and icons, the glossy upgrade icons, the painted upgrade board, card and buttons, the painted coin and sugar cube, the other money icon options: coins and 25 seeds, the before-wave warning's ribbon and sign, the Shield and Giant mutations, the AUTO button; Nov 30: the butterfly, the ladybug, firebug, hedgehog, squirrel and wasp with their strips and splashes, the rejected boss ideas, the cherry with an Uzi), same folders |
| `squished_assets/map_layout8/`, `bush_set/`, `previews/` | The earlier arena (on hold) |
| `scripts/` | Python tools that made everything: rigs, previews, main_screen_mockup.py, stage_hud.py, floor_up.py, enemies_kitchen.py; Nov 30: new_enemy_anim.py (ants, bosses), boss_pose_anim.py, drama_pieces.py, cut_sheet.py, cut_grid.py |

The scripts were written for a working folder at `/home/claude/` (assets in `/home/claude/squished_assets`), so
a few paths may need changing. Artem's full design doc (Game Guide) is at
https://claude.ai/artifact/DMFubKZovq1q8h649TNehi. It's private, so ask him if you need something from it.
