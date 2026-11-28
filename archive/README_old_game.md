# gameAssets_v3 – Squished Battler

Art and tools for **Squished Battler**, a portrait 9:16 auto-battler for Google Play. Fruits and veggies run
for the top of the arena while a black ant army tries to eat them; every kill leaves juice on the floor.
All art was drawn with Gemini and then cut out, animated and put together with the Python tools in `scripts/`.

Author: Artem (zzqxck)

Notes for Claude Code (rules, units, animation specs, map format, tech plan): [CLAUDE.md](CLAUDE.md)

## Folders

| Folder | What's in it |
| --- | --- |
| `squished_assets/fullres/` | The Gemini character sheets at full size |
| `squished_assets/cutouts/`, `parts/` | Characters cut out as transparent PNGs (bodies, scared bodies, legs) |
| `squished_assets/anim/` | Every animation strip: walk, ant bite, fruit bitten and eaten |
| `squished_assets/anim_export/` | Game-ready strips with a README (frame sizes, frame counts, fps) |
| `squished_assets/marks/` | Death splashes: 8 shapes per unit, each with a 14-frame pop animation |
| `squished_assets/bush_set/` | The hedge drawing every bush is cut from, and the dirt floor |
| `squished_assets/previews/` | First Gemini previews of the character sheets, fruit bits and the HUD kit |
| `squished_assets/map_v3/` | Layout 1 (13 x 23), the first approved map |
| `squished_assets/map_layout2` … `map_layout8` | The map versions, ending with the current 18 x 32 map |
| `scripts/` | The tools that built everything (map engine, rigs, splash generator) |
| `game/`, `project.godot` | The Godot battle test (see below) |

## Battle test (Godot)

Fruits and veggies start in the bottom rows of layout 8, the ants at the top, and one round plays itself.

1. Install **Godot 4.7** (the standard version, not .NET) from godotengine.org.
2. In Godot: **Import**, pick `project.godot` in this folder, then **Import & Edit**. The first time it
   imports the art, which takes a minute or two.
3. Press **F5** (or the Play button). After the round, click to play again. Press **R** to restart any time.

Every gameplay number (armies, speeds, how long eating takes, round time) is in `game/config.gd`.

Handy previews in `squished_assets/`: `brawlers_walking.gif`, `ants_eating_fruits.gif`, `death_splashes_all.png`.
`squished_animations.zip` and `walk_animations.zip` are zipped copies of the export folders.

## Current map: layout 8

18 x 32 tiles, 1072 x 1907 px (about a 1080 x 1920 phone screen).

- Map: `squished_assets/map_layout8/map_layout8.png`
- Plan with routes: `squished_assets/map_layout8/map_layout8_plan.png`
- Grid: `squished_assets/map_layout8/layout8.txt` (one line per row, top row first)
- Linked ant holes: `squished_assets/map_layout8/layout8_holes.json` (`[row, col]` pairs)

Grid letters:

| Letter | Tile | Rule |
| --- | --- | --- |
| `.` | Floor | Walkable |
| `#` | Box | Wall; only the Strong Ant can chew through it |
| `g` | Bush | Walkable; hides fruits from ants |
| `w` | Water | Nobody walks on it; you can see and shoot across it |
| `b` | Bridge | Water with a wooden bridge over it; walkable for everyone |
| `h` | Ant hole | Ants only: walk in, pop out of the linked hole; fruits go around it |

Fruits start in the bottom rows and escape off the top edge; ants come in at the top.

### Rebuilding a map

```
python3 scripts/map_engine.py squished_assets/map_layout8/layout8.txt map.png
```

Change the letters in a layout file and run it again: boxes become walls of the right length, bushes join
boxes at the same height, water blocks that touch join into one body, bridges and ant holes are drawn on top.
The scripts were written for a working folder at `/home/claude/`, so a few paths inside them may need changing.
