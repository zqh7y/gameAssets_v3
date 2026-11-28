# Squished Battler – notes for Claude Code

Squished Battler is a portrait 9:16 auto-battler for Android / Google Play. Fruits and veggies run for the
top of the arena while a black ant army tries to eat them; every kill leaves juice on the floor.
This repo holds all the art made so far, the Python tools that built it and a first battle test in Godot
(see "Battle test"). The rest of the game is not coded yet.

## Working with Artem

- Artem (GitHub `zqh7y`) owns the game and builds everything with AI. He doesn't write code himself, so keep
  explanations short and simple, and give him things he can run or look at. He may write in English or Russian.
- Every rule below is his decision. Ask him before changing rules, units, the map or the look.
- Art comes from Gemini, code comes from you. Use the images in this repo as they are: don't redraw, restyle
  or recolour approved art. If an asset is missing, say which one instead of inventing a new style.
- Keep all gameplay numbers (speeds, HP, bite time, round time, chances) in one config file so they're easy to tune.

## Rules

- The player always plays the fruits and veggies; a smart bot plays the ants. Battles are fully automatic;
  the player only drafts cards between rounds.
- Fruits start in the bottom rows and escape off the top edge. Ants come in at the top edge and eat fruits.
- **Draft:** before each round each side picks 3 times, choosing 1 of 3 cards. The loser of the last round picks
  4 times. Cards look like "+5 Grapes", "+2 Cherry", "x2 Cherry", "+4 Small Ants", "+1 Queen", "x2 Small Ants":
  "+N" adds units, "xN" multiplies what you already have. Drafted units come back every round and keep adding up.
- **Round:** ends when every fruit is eaten or has escaped, 40 seconds max. Fruits win the round if 10% or more
  of them escape; otherwise the ants win.
- **Match:** 3 hearts each; losing a round costs 1 heart, so a match lasts 5 rounds at most.
- **Escape bonus:** every fruit that escaped comes back next round holding an AK-47 and shoots ants. That is the
  only way ants die. Normal fruits never hurt ants; they only slow them down or are hard to catch.
- **Ant bot:** drafts cleverly. First version: the player always plays fruits against the bot.

## Units

Sizes are in map tiles (width x height). "Scale" is what to multiply the art by so the unit has that size on the
18 x 32 map (tile 59.55 px); it's worked out from the drawn body across all walk frames.

| Unit | Skill | Size | Scale |
| --- | --- | --- | --- |
| Grape | Comes as a bunch of 5 separate grapes; each is fast and weak | 1.0 x 1.0 | 0.200 |
| Cherry | One piece with about 2x a grape's HP: the tank | 1.1 x 1.1 | 0.221 |
| Malina (raspberry) | When eaten, splits into 3 mini malinas that keep running | 1.1 x 1.1 | 0.238 |
| Mini malina | Made by a malina's split | 1.0 x 1.0 | 0.309 |
| Tomato | When eaten, leaves a slippery red puddle; ants in it slip and slow down | 1.15 x 1.1 | 0.221 |
| Potato | When eaten, leaves a green juice puddle that lures some ants (not all) for a while | 1.2 x 1.15 | 0.202 |
| Avocado | When eaten, its pit survives and keeps rolling to the top | 1.15 x 1.25 | 0.217 |
| Avocado pit | Rolls instead of walking; the guide says ants can't eat it (an eaten strip exists anyway) | 1.0 x 1.0 | 0.462 |
| Small Ant | Basic swarm unit; comes in big numbers | 1.0 x 1.0 | 0.260 |
| Fast Ant | Quick but weak | 1.05 x 1.0 | 0.220 |
| Strong Ant | Big jaws, eats fast, chews through boxes | 1.2 x 1.15 | 0.182 |
| Queen | Big and slow; lays eggs that hatch Small Ants | 1.2 x 1.25 | 0.168 |

## Look

- Minimal, chunky and cute: thick black hand-drawn outlines (#1A1A1A), flat colours, a few shading strokes.
- Characters are seen straight-on from the side. Fruits have 2 dot eyes and thin stick legs; they get a scared
  face while being eaten. Ants are black with white dot eyes. Ants are drawn facing right: flip them to go left.
- Armed fruits: 2 small round floating hands in the fruit's colour holding a plain AK-47 low; the face stays visible.
- No text inside images: all text is added in code (suggested font: Lilita One).
- Juice splashes stay on the floor for the whole round.

## Animations

`squished_assets/anim_export/README.txt` has every file with its frame count, frame size and fps. In short:

- Each file is one horizontal strip of equal frames: frame width = image width / frames, play left to right.
- **Walk** (loop): fruits 8 frames at 10 fps; avocado pit rolls, 12 frames at 15 fps; ants 8 frames at
  12 fps (small), 18 (fast), 8 (strong) and 6 (queen).
- **Bite** (ants, loop while eating): 8 frames at 12 fps; the mandibles shut on the 5th frame.
- **Bitten** (fruits, 4 still frames): 0-3 bites taken out, use them for 100 / 75 / 50 / 25% health. Flip when the
  ant bites from the right.
- **Eaten** (fruits, play once): 32 frames at 12 fps, which lines up with 4 loops of the bite. Flinches on frames
  4, 12 and 20, swallowed on 28-30, frame 31 is empty.
- Fruit frames stand on a line 30 px above the bottom edge, centred left to right.

## Death splashes

`squished_assets/anim_export/death_splashes/` (same files in `squished_assets/marks/`):

- 8 shapes per unit: `{unit}_splash_{0..7}.png` (the finished splash) and `{unit}_splash_{0..7}_anim.png`
  (14-frame pop at 24 fps; the last frame is the finished splash). Files are square and the splash is centred.
- Every death: pick one of the 8 at random, turn it to a random angle, mirror it half the time, scale 0.9-1.1.
- Start it on frame 29 of a fruit's eaten strip (or when an ant dies), centred where the unit stood. Draw it
  on the floor layer, under bushes, boxes and characters. It uses the same pixel scale as the character art.

## Map

The current map is **layout 8**: 18 x 32 tiles, 1072 x 1907 px, which fits a 1080 x 1920 phone screen.

- Image: `squished_assets/map_layout8/map_layout8.png`; the plan with routes: `map_layout8_plan.png`.
- Grid: `squished_assets/map_layout8/layout8.txt`, one line per row, top row first.
- Tile size and origin in px: `map_layout8_grid.json`. Linked ant holes: `layout8_holes.json` (`[row, col]` pairs).
- Older versions: `squished_assets/map_v3/` (layout 1, 13 x 23, the first approved map) and the `map_layout2` to
  `map_layout7` folders (layout 6, the 3-bridge river, is inside `map_layout5`).
  Artem wants about 6 hand-made layouts in the end, with one picked at random each match.

| Letter | Tile | Rule |
| --- | --- | --- |
| `.` | Floor | Walkable |
| `#` | Box | Wall. Only the Strong Ant can chew through it |
| `g` | Bush | Walkable. Fruits inside are hidden from ants |
| `w` | Water | Nobody can walk on it; units can still see and shoot across it |
| `b` | Bridge | Water with a bridge over it; walkable for everyone |
| `h` | Ant hole | Ants only: walk in, pop out of the linked hole about 1 s later. Fruits go around it |

Suggested but not tested yet:
- Units walk through each other, so ants can't block a bridge.
- Each ant hole waits about 3 s before it can be used again.
- The Strong Ant chews bunker and fence boxes to expose hidden fruits, never the gate wall, which would open new
  exits for the fruits.

**Important for coding:** `map_layout8.png` is baked into one image. In the game, units have to pass behind boxes
and inside bushes, and Strong Ants break boxes, so boxes and bushes need to be separate sprites drawn in depth order:
lower on the screen means drawn in front. `scripts/map_engine.py` builds every box and bush separately before it
flattens them, so it can be extended to export a floor image plus one sprite per box and bush with its position.

`python3 scripts/map_engine.py <layout.txt> <out.png>` rebuilds a map from a grid. The scripts were written for a
working folder at `/home/claude/` (assets in `/home/claude/squished_assets`), so a few paths may need changing.

## Tech plan

- Godot 4 with GDScript, written entirely by Claude Code, for Android and Google Play, portrait 1080 x 1920.
- First version: only the battle arena and the round loop (draft, battle, result, repeat) for testing.
  No home screen, shop, collection, settings or logo yet.
- First-version UI: 3 draft cards (fruit card, ant card, card back), a top bar (round, hearts for both sides,
  escaped counter, timer), banners (round won or lost, victory, defeat) and a Play Again button.
- Feel: screen shake, hit-stop and squishy, satisfying kills. Sounds come later.

## Battle test

Godot 4.7, `project.godot` at the repo root so the art is used straight from `squished_assets/`; the code is in
`game/`. `.gdignore` files keep Godot from importing the work folders; `.godot/` and `*.import` are not committed
(the `[importer_defaults]` in `project.godot` turn mipmaps on for every texture, since the art is drawn ~5x bigger
than it is shown).

- One round on layout 8: fruits in the bottom rows, ants in the top rows, test armies from `game/config.gd`
  (all gameplay numbers are there; most are guesses). No draft, hearts, AK or unit skills yet.
- Fruits path-find to the top edge (around boxes, water and ant holes, over bridges). Inside bushes they are
  hidden from ants and drawn faded (stand-in until bushes are separate sprites).
- Ants chase the nearest fruit they can see, use linked ant holes when quicker (1 s inside, 3 s cooldown per
  pair), go to where a fruit was last seen when it hides, and wander otherwise. Units walk through each other.
- Eating: the ant grabs the fruit, which stops; the fruit's eaten strip and the ant's bite loop play together
  at 12 fps x (ant `eat` / fruit `hp`), so a cherry takes longer than a grape. The ant steps in to each new
  bite mark using `game/data/unit_meta.json` (made by `python3 scripts/godot_unit_meta.py`). The death splash
  starts on frame 29. The bitten stills are not used yet (nothing interrupts eating).
- Headless check: `godot --headless --path . --fixed-fps 60 --quit-after 2500` prints the round result.

## What's missing

- The AK kit, effects and cards have no art yet (Artem deleted their first Gemini previews).
- Fruit bits and the HUD kit only exist as 768-px Gemini previews in `squished_assets/previews/`. They need
  full-size versions and cut-outs.
- Armed fruits still have to be put together from the AK kit, the hands and the bodies.
- Effect animations: malina splitting, the avocado pit popping out, the tomato and potato puddles, queen eggs
  hatching, a box breaking, the ant hole teleport, muzzle flash and bullets, dust, hit stars, a sparkle when a
  fruit escapes, leaves when a bush rustles.
- Separate map sprites for boxes and bushes (see Map).
- Sounds.

## Where things are

| Path | Contents |
| --- | --- |
| `squished_assets/anim_export/` | Game-ready animation strips and death splashes, with README.txt |
| `squished_assets/anim/` | Every animation strip and work file |
| `squished_assets/cutouts/` | Whole characters, approved box and bush tiles, grass marks |
| `squished_assets/parts/`, `fullres/` | Cut-out character parts and the full-size Gemini sheets |
| `squished_assets/bush_set/` | The hedge drawing all bushes are cut from, and the dirt floor |
| `squished_assets/map_layout8/` | The current map |
| `squished_assets/previews/` | Gemini previews: the character sheets, fruit bits and the HUD kit |
| `scripts/` | Python tools: map engine, water, bridges, ant holes, rigs, splash generator |
| `project.godot`, `game/` | The Godot battle test: `config.gd` (all numbers), `battle.gd`, `fruit.gd`, `ant.gd`, `arena.gd` |

Artem's full design doc (Game Guide) is at https://claude.ai/artifact/DMFubKZovq1q8h649TNehi. It's private, so ask
him if you need something from it.
