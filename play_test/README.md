# Web play test

A quick playable web version of the main screen (Nov 29-30 2026), made so Artem could try the feel before the Godot
game exists. It uses the real art and has every rule and number of the main screen in its `CONFIG` (top of
`index.html`): waves and floors, the 3 roads, the enemy mutations (one a wave, its icon on the side), the DPS box (your
DPS / the DPS the wave needs, from `recommendedDps()`), the red edges at low health, upgrades with milestones and prices.

Nov 30: every enemy is an ant; the 6 bosses on wave 10 (with Gemini's poses: they walk, strike, headbutt and roar);
the skills, the fruit friends and the cherry's guns; sounds made in code (WebAudio); the combo badge, WAVE CLEAR!,
PERFECT!, slow motion, offline seeds; the boss fight's drama (`CONFIG.bossFx`: WARNING, dark kitchen, stomps, roar,
the boss bar with its face, BOSS DOWN!). See `squished_assets/ui/drama/README.txt`.

Its pictures are made by `scripts/web_play_export.py` into `play_test/assets/` (not in git; it copies and resizes art
from `squished_assets/`). Artem plays it as a claude.ai artifact.
