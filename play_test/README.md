# Web play test

A quick playable web version of the main screen (Nov 29 2026), made so Artem could try the feel before the Godot game
exists. It uses the real art and has every rule and number of the main screen in its `CONFIG` (top of `index.html`):
waves and floors, the 3 roads, the enemy mutations (one a wave, its icon on the side), the DPS box (your DPS / the
DPS the wave needs, from `recommendedDps()`), the red edges at low health, upgrades and prices.

Its pictures are made by `scripts/web_play_export.py` into `play_test/assets/` (not in git; it copies and resizes art
from `squished_assets/`). Artem plays it as a claude.ai artifact.
