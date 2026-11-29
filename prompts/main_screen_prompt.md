Build the first playable version of Squished Battler's main screen in Godot 4 (GDScript) for Android, portrait 1080 x 1920, in this repo (zqh7y/gameAssets_v3).

First read CLAUDE.md, then these, and look at the mockup: the finished screen must look like it.
- squished_assets/ui/main_screen/main_screen_mockup.png, README.txt, layout.json (every UI piece, where it goes, text styles, how it behaves)
- squished_assets/ui/stage_banner/README.txt (the stage line at the top)
- squished_assets/ui/floor_up/README.txt (the FLOOR N screen after wave 10)
- squished_assets/battle_area/kitchen/README.txt (the kitchen and how it moves)
- squished_assets/anim_export/README.txt (every animation strip: frames, sizes, fps, JSON points)
The Python scripts that made the preview videos show the same logic: scripts/enemies_kitchen.py (the fight), scripts/stage_hud.py, scripts/floor_up.py, scripts/kitchen_anim.py, scripts/main_screen_mockup.py.

SETUP
- Make the Godot project in a new folder game/ (game/project.godot), not at the repo root (Godot would import all 400 MB of work files).
- Copy only the files the game uses from squished_assets/ into game/assets/, keeping their folders and names, with a small script (game/tools/sync_assets.py) so new art can be pulled in again later. Never edit, redraw or recolour the art.
- Base size 1080 x 1920, stretch mode canvas_items, aspect expand (taller phones get a longer upgrade list).
- Every number (damage, health, speeds, prices, rewards, which enemies each wave has, how much stronger each floor gets) goes in one config file: game/config/balance.json. Where something isn't decided, pick a simple default, put it there, and list it for Artem at the end.

THE FIGHT (top 1000 px)
- The kitchen: its layers and moving props exactly as its README and layout.json say, scaled 1.302 and shown from its left edge (picture x 0 to 829). Fighters stand on y 870.
- The cherry stands at x 249 and shoots the nearest enemy with its AK-47: anim_export/shoot/cherry_ak47_* (idle when nothing is in range; muzzle, barrel angle and shell points from cherry_ak47.json; bullet, shell, smoke, muzzle flash and hit sparks from anim_export/shoot/fx). Play each shot's frames at 24 fps (snappy recoil) and hold the rest pose until the next shot, so any fire rate up to 8 shots a second looks right. Damage, fire rate and crits come from the upgrades.
- Enemies come in from the right edge and walk to the cherry: small ant, fast ant, mouse (run strip), butterfly (fly strip, zig-zagging in the air). At the cherry they attack: ants loop their bite strip, the mouse loops its grab strip (bite on frame 3), the butterfly lands on the cherry and drinks (drink strip). Every attack takes some of the cherry's health.
- A hit flashes the enemy white and pushes it back a little. A popped enemy plays one of its 4 pop-apart strips (anim_export/ant_death) and leaves a juice splash lying flat on the counter (random angle, squashed to 50% height); the splashes stay until the next floor. Every pop gives coins, and a couple of coin icons fly up to the coin counter.
- Sizes on screen: the units table in CLAUDE.md (cherry 0.755 of the art, small ant 0.444, fast ant 0.376, mouse 0.547, butterfly 0.619).
- Waves and floors: 10 waves per floor, floors never end. A wave is cleared when all its enemies are popped; the next one comes after a short pause, and enemies get stronger every floor. After wave 10 the stage line runs to its flag, then the floor-up screen plays (the fight pauses), then the next floor starts. If the cherry's health reaches 0, the same floor starts again from wave 1 with full health.
- Health Regen heals the cherry slowly. Show its health as a small bar above it (there is no art for it yet: draw a simple rounded bar in code in the game's style and list it as missing art).

OVER THE FIGHT (positions in layout.json)
- Top bar: power (one number made from all the upgrades), coins, sugar cubes, and the menu button (opens nothing yet).
- The stage line under it, exactly as its README says (dots fill, the current dot glows, the flag flaps, the numbers pop).
- The quest note: a short chain of quests in the config (for example pop 20 ants, reach floor 2, upgrade Damage to level 5) with its progress. When one is done the red alert badge shows; a tap gives its sugar cubes and the next quest comes.
- The side tab, the 6 skill slots and AUTO: only the looks for now. The "+" slot and the locked slots show a small "Coming soon" on the dark pill; AUTO switches on and off.

THE UPGRADES (bottom)
- The wooden board with a scrolling list of 6 upgrade cards: Damage, Health, Health Regen, Fire Rate, Crit Chance, Crit Damage. Each shows its icon, level, name, value and a green Upgrade button with the price in coins (the grey button when you can't pay). A tap buys one level; holding the button keeps buying. Prices go up every level.
- The tab bar: 6 tabs. Hero is open and selected; the others show their padlock and "Coming soon".
- All text is drawn in code with Lilita One (squished_assets/ui/stage_banner/fonts), with the colours, sizes and outlines from the main screen README. Big numbers are short: 1.2K, 3.4M, 5.6B.

ALSO
- Save everything (coins, sugar cubes, upgrade levels, floor, wave, quest) on the phone and load it on start.
- Feel: small screen shakes, the quick white flash on hits, squishy pops. No sounds yet.
- It must run in the Godot editor with F5. If you can run Godot where you are, run the project headless to catch errors and compare a screenshot with the mockup.
- Write game/README.md: how to open and run it, in a few short simple steps for Artem (he doesn't write code).
- Commit and push to main with Artem as the only author (no Co-Authored-By lines).
- At the end, tell Artem in a few short, simple lines what works, what is still a placeholder, and every number or rule you chose that he should check.
