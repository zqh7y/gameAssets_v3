Build the first playable version of Squished Battler's main screen in Godot 4 (GDScript) for Android, portrait 1080 x 1920, in this repo (zqh7y/gameAssets_v3). If a game/ folder already exists from an earlier run of an older version of this prompt, change it to match this one instead of starting over.

First read CLAUDE.md, then these, and look at the mockup: the finished screen must look like it.
- squished_assets/ui/main_screen/main_screen_mockup.png, README.txt, layout.json (every UI piece, where it goes, text styles, how it behaves, unit sizes)
- squished_assets/ui/stage_banner/README.txt (the stage line at the top)
- squished_assets/ui/floor_up/README.txt (the FLOOR N screen after wave 10)
- squished_assets/ui/mutations/README.txt (enemy mutations, their icons on the side, the 3 roads)
- squished_assets/ui/drama/README.txt (the boss fight's drama, the boss bar, the alerts and the combo badge)
- squished_assets/ui/skills/README.txt and squished_assets/ui/effects/README.txt (the skills, the effect pieces)
- squished_assets/enemies/boss/README.txt and squished_assets/anim_export/bosses/README.txt (the 6 bosses and their strips)
- squished_assets/anim_export/ant_enemies/README.txt (the fire ant, wasp ant and butterfly ant)
- play_test/index.html: a web play test of this screen that Artem played. Copy its rules and start from its CONFIG numbers (put them in balance.json).
- squished_assets/battle_area/kitchen/README.txt (the kitchen and how it moves)
- squished_assets/anim_export/README.txt (every animation strip: frames, sizes, fps, JSON points)
The Python scripts that made the preview videos show the same logic: scripts/enemies_kitchen.py (the fight), scripts/stage_hud.py, scripts/floor_up.py, scripts/kitchen_anim.py, scripts/main_screen_mockup.py.

SETUP
- Make the Godot project in a new folder game/ (game/project.godot), not at the repo root (Godot would import all 400 MB of work files).
- Copy only the files the game uses from squished_assets/ into game/assets/, keeping their folders and names, with a small script (game/tools/sync_assets.py) so new art can be pulled in again later. Never edit, redraw or recolour the art. Nothing from squished_assets/unused/.
- Base size 1080 x 1920, stretch mode canvas_items, aspect expand (on taller phones the upgrade board just gets taller).
- Every number (damage, health, speeds, prices, rewards, which enemies each wave has, how much stronger each floor gets) goes in one config file: game/config/balance.json. Where something isn't decided, pick a simple default, put it there, and list it for Artem at the end.

THE SCREEN, TOP TO BOTTOM (positions in layout.json)
- y 0-558, the fight: the whole kitchen, scaled 0.785 to fit the width and cut just under the counter top.
- Over the fight: only three small pills at the top (seeds, the money, on the left; sugar cubes on the right; the DPS box between them) and the stage line under them. There is no power score, menu button, quest note or side tab.
- y 558-698, the skill band: one flat brown colour (#7A4E2C, a dark line along its top) with the 6 skill slots on it. There is no AUTO button (Artem deleted it).
- y 692 to the bottom, the upgrades: the wooden tray with 6 upgrade cards, all in the flat cartoon style of their icons. There is no tab bar.

THE FIGHT
- The kitchen: its layers and moving props exactly as its README and layout.json say, at scale 0.785 (1080 / 1376), the whole width shown, cut at y 558. The cherry stands on y 524.
- 3 roads: enemies walk on 3 roads across the counter, feet on y 492, 524 and 549 (draw back to front), spread so they don't all take the same road (the mutations README says how). Every enemy is always its own size: no road, mutation or split makes it bigger or smaller (Artem).
- The cherry stands at x 150 and shoots the nearest enemy with its AK-47: anim_export/shoot/cherry_ak47_* (idle when nothing is in range; muzzle, barrel angle and shell points from cherry_ak47.json; bullet, shell, smoke, muzzle flash and hit sparks from anim_export/shoot/fx). Play each shot's frames at 24 fps (snappy recoil) and hold the rest pose until the next shot, so any fire rate up to 8 shots a second looks right. Damage, fire rate and crits come from the upgrades.
- Enemies come in from the right edge and walk all the way to the cherry. Every enemy is an ant (Artem, Nov 30): small ant, fast ant, fire ant (in groups of 3), wasp ant (flies 200 px up, hovers in front of the cherry and stings) and butterfly ant (flies higher, tougher); the new ants' strips are in squished_assets/anim_export/ant_enemies (README, ant_enemies.json). The butterfly, the mouse, the ladybug, firebug, wasp, squirrel and hedgehog were dropped (their files are in squished_assets/unused/: never use them). Roles, numbers and the wave each kind first shows up are in the play test's CONFIG. Build each wave like the play test's buildWave(): a health budget per wave, filled with kinds picked at random from the ones that are in, all equally likely (the fire ants' group of 3 a third as often). At the cherry they attack: walkers loop their bite strip, flyers their sting strip. Every attack takes some of the cherry's health.
- Wave 10 of every floor has a boss: one of the 6 mutant ant bosses in turn (squished_assets/enemies/boss, strips in anim_export/bosses with bosses.json), with half a wave of ants around it. Everything about it is in squished_assets/ui/drama/README.txt and the play test: the WARNING before it, the dark kitchen, its heavy steps (shake and dust on its stomp frames), its stop and roar, its health bar with its face (the only enemy with a bar), its strike and head attack in turn (attack and attack2), the furious look under 35% health, its big death, BOSS DOWN!. Their specials: the king calls 3 small ants every 4 s (it points up: frame 2 of its attack strip), the four-armed one hits twice as often, the radioactive one heals all the time. A boss drops sugar cubes (3, +1 per floor) and gives a fruit friend.
- A hit flashes the enemy white and pushes it back a little. A popped enemy plays one of its 4 pop-apart strips (anim_export/ant_death) and leaves a juice splash lying flat on the counter (random angle, squashed to 50% height); when the next wave starts, the splashes fade away in 0.5 s (Artem: a clean floor every wave). Every pop gives seeds (the money: ants carry seeds), and a couple of seed icons fly up to the seed counter.
- Sizes on screen (multiply the art, every strip of the unit, by these): cherry 0.455, small ant 0.268, fast ant 0.227, fire ant 0.3085, wasp ant 0.3117, butterfly ant 0.3509, each boss its "on_screen" in bosses.json (about 0.59-0.62) (also in layout.json "units_on_screen" and the units table in CLAUDE.md).
- Fruit friends: one more for every boss beaten (grape with an M4A1, malina with a shotgun, tomato with an Uzi, potato with an RPG, avocado with a sniper), standing on the back of the counter and shooting by themselves (strips in anim_export/shoot, places and numbers in the play test's CONFIG.friends). The cherry gets a stronger gun every 5 floors: AK-47, M4A1 (floor 6), shotgun (11), sniper (16) (anim_export/shoot/cherry_*; CONFIG.guns). NEW FRIEND! and NEW GUN! popups.
- Waves and floors: 10 waves per floor, floors never end. A wave is cleared when all its enemies are popped; the next one comes after a short pause, and enemies get stronger every floor. After wave 10 the stage line runs to its flag, then the floor-up screen plays (the fight pauses), then the next floor starts. If the cherry's health reaches 0, the same floor starts again from wave 1 with full health.
- Mutations: every wave the enemies get exactly 1 mutation, never the same one twice in a row (Speedy, Swarm, Armor, Regen, Dodge, Jump, Split, Rage, Ghost, Bomb; Artem removed Shield and Giant), shown only as a small icon on the right side of the fight (tap it for its name; no warning over the fight), exactly as squished_assets/ui/mutations/README.txt and the play test do. A shot aimed at an enemy standing right at the gun hits at once (bullets also check their whole path each frame, so none skip through an enemy).
- Health Regen heals the cherry slowly. Show its health as a small bar above it (there is no art for it yet: draw a simple rounded bar in code in the game's style and list it as missing art). Enemies have no health bars (Artem). When the cherry is under 35% health, the fight's edges glow red and pulse, faster the lower it gets (main screen README).

OVER THE FIGHT AND THE SKILL BAND
- Seeds pill: the seed count, then " - N/sec" in smaller pale-yellow text, for example "973 - 12/sec". N is how many seeds came in per second over the last 10 seconds, updated every second (the 10 goes in the config).
- Sugar cubes pill: just the count. Bosses give them (3, +1 per floor); nothing spends them yet.
- DPS box (between them): "DPS 62 / 85", the cherry's DPS / the DPS this wave needs; the cherry's number is light red while it is below. Your DPS = damage x fire rate x (1 + crit chance x (crit damage - 1)). The wave's DPS is worked out when the wave starts, exactly like the play test's recommendedDps() (its numbers in the config). A tap on the box says what it shows.
- The stage line, exactly as its README says (dots fill, the current dot glows, the flag flaps, the numbers pop).
- The 6 skill slots work: Grenade, Rapid Fire, Freeze, Juice Rain, Heal, Seed Rush, one unlocking every floor or so (squished_assets/ui/skills/README.txt, CONFIG.skills): tap to use, then a cooldown pie; locked ones show the padlock; NEW SKILL! pops up when one unlocks.
- The feel, as in the play test: the combo badge for kill streaks and DOUBLE!/TRIPLE!, a new wave's number sweeping across, WAVE CLEAR! with bonus seeds and PERFECT! (no hit taken: x2), slow motion on a wave's last kill, a milestone every 10 upgrade levels (a bigger jump, a gold flash and a star), seeds earned while away (the moon popup, half the seeds per second you had, up to 8 hours).

THE UPGRADES (bottom)
- The wooden tray (9-slice, its bottom edge at the bottom of the screen) with 6 upgrade cards on the card art: Damage, Health, Health Regen, Fire Rate, Crit Chance, Crit Damage. Each shows its icon (no circle behind it), level, name, value and a green Upgrade button with the price in seeds (the grey button when you can't pay). A tap buys one level; holding the button keeps buying. Prices go up every level.
- All text is drawn in code with Lilita One (squished_assets/ui/stage_banner/fonts), with the colours, sizes and outlines from the main screen README. Big numbers are short: 1.2K, 3.4M, 5.6B.

ALSO
- Save everything (seeds, sugar cubes, upgrade levels, floor, wave) on the phone and load it on start.
- Feel: small screen shakes, the quick white flash on hits, squishy pops. Sounds: the play test makes simple ones in code (its SFX table); in Godot make similar placeholders and list real sounds as missing (Gemini music may come later).
- It must run in the Godot editor with F5. If you can run Godot where you are, run the project headless to catch errors and compare a screenshot with the mockup.
- Write game/README.md: how to open and run it, in a few short simple steps for Artem (he doesn't write code).
- Commit and push to main with Artem as the only author (no Co-Authored-By lines).
- At the end, tell Artem in a few short, simple lines what works, what is still a placeholder, and every number or rule you chose that he should check.
