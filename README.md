# gameAssets_v3 – Squished Battler

Art and tools for **Squished Battler**, a portrait 9:16 game for Google Play: cute fruits and veggies against the
black ants (and other little kitchen pests) that want to eat them; every kill leaves juice on the floor.
The main screen is an idle game laid out like Legend of Slime: a cherry with an AK-47 holds a kitchen counter against
endless waves of enemies on top, and you buy upgrades at the bottom.
All art was drawn with Gemini and then cut out, animated and put together with the Python tools in `scripts/`.

Author: Artem (zzqxck)

Notes for Claude Code (the main screen, units, animation specs, tech plan): [CLAUDE.md](CLAUDE.md)

![The main screen](squished_assets/ui/main_screen/main_screen_mockup.png)

## Folders

| Folder | What's in it |
| --- | --- |
| `squished_assets/ui/main_screen/` | The main screen: mockup, README, layout.json and every UI piece |
| `squished_assets/ui/stage_banner/` | The stage line (map name, floor-wave, 10 wave dots) and the Lilita One font |
| `squished_assets/ui/floor_up/` | The FLOOR N screen after every 10th wave |
| `squished_assets/battle_area/kitchen/` | The kitchen counter the fight happens on: moving layers and preview videos |
| `squished_assets/anim_export/` | Game-ready strips with a README: walking, biting, shooting, popping apart, butterfly, death splashes |
| `squished_assets/enemies/` | The butterfly (Gemini sheets, parts) and the new enemies' art (ladybug, firebug, hedgehog, squirrel, wasp) |
| `squished_assets/weapons/`, `shoot/` | Gun parts, shooting effects and preview videos |
| `squished_assets/fullres/`, `cutouts/`, `parts/`, `anim/` | Full-size Gemini sheets, cut-out characters and parts, work strips |
| `squished_assets/marks/` | Death splashes: 8 shapes per unit, each with a 14-frame pop animation |
| `squished_assets/unused/` | Things that were dropped (strong ant, queen, the mouse, earlier UI tries) |
| `squished_assets/map_layout8/`, `map_v3/`, `map_layout2` … `7`, `bush_set/`, `previews/` | The earlier top-down arena (on hold) |
| `scripts/` | The tools that built everything |

## The earlier top-down arena (on hold)

Before the main screen the game was planned as a top-down auto-battler on an 18 x 32 tile map (layout 8,
1072 x 1907 px, `squished_assets/map_layout8/`). The grid letters: `.` floor, `#` box, `g` bush, `w` water,
`b` bridge, `h` ant hole. Rebuild a map with:

```
python3 scripts/map_engine.py squished_assets/map_layout8/layout8.txt map.png
```

The scripts were written for a working folder at `/home/claude/`, so a few paths inside them may need changing.
