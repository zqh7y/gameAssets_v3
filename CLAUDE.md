# New game – notes for Claude Code

Artem is starting a new game. The only things carried over from his last game (Squished Battler) are the
characters: the fruits and veggies and the black ants, with their pictures and animations. Nothing else.
The rules, the map, the tech and the name of the new game are not decided yet: ask Artem, don't assume
anything from the old game. Everything from the old game is in `archive/` (see the end of this file).

## Working with Artem

- Artem (GitHub `zqh7y`) owns the game and builds everything with AI. He doesn't write code himself, so keep
  explanations short and simple, and give him things he can run or look at. He may write in English or Russian.
- Every rule is his decision. Ask him before deciding rules, units, a map or the look.
- Art comes from Gemini, code comes from you. Use the images in this repo as they are: don't redraw, restyle
  or recolour approved art. If an asset is missing, say which one instead of inventing a new style.
- Keep all gameplay numbers in one config file so they're easy to tune.

## The characters

| Fruits and veggies | Ants |
| --- | --- |
| Grape | Small Ant |
| Cherry | Fast Ant |
| Malina (raspberry) | Strong Ant |
| Mini malina | Queen |
| Tomato | |
| Potato | |
| Avocado | |
| Avocado pit | |

What each one does in the new game is not decided yet.

## Look

- Minimal, chunky and cute: thick black hand-drawn outlines (#1A1A1A), flat colours, a few shading strokes.
- Characters are seen straight-on from the side. Fruits have 2 dot eyes and thin stick legs; they get a scared
  face while being eaten. Ants are black with white dot eyes. Ants are drawn facing right: flip them to go left.
- No text inside images: all text is added in code.

## Animations

`squished_assets/anim_export/README.txt` has every file with its frame count, frame size and fps. In short:

- Each file is one horizontal strip of equal frames: frame width = image width / frames, play left to right.
- **Walk** (loop): fruits 8 frames at 10 fps; avocado pit rolls, 12 frames at 15 fps; ants 8 frames at
  12 fps (small), 18 (fast), 8 (strong) and 6 (queen).
- **Bite** (ants, loop while eating): 8 frames at 12 fps; the mandibles shut on the 5th frame.
- **Bitten** (fruits, 4 still frames): 0-3 bites taken out, for 100 / 75 / 50 / 25% health. Flip when the
  ant bites from the right.
- **Eaten** (fruits, play once): 32 frames at 12 fps, which lines up with 4 loops of the bite. Flinches on frames
  4, 12 and 20, swallowed on 28-30, frame 31 is empty.
- Fruit frames stand on a line 30 px above the bottom edge, centred left to right.
- The art is drawn big (a grape's walk frame is 296 x 370 px); scale it down in the game.

## Where things are

| Path | Contents |
| --- | --- |
| `squished_assets/anim_export/` | Game-ready animation strips (walk, bite, bitten, eaten), with README.txt |
| `squished_assets/anim/` | Every animation as single frames and strips (work files) |
| `squished_assets/walk_export/` | Walk strips only (an older export of the same walks) |
| `squished_assets/cutouts/` | Each character cut out as one transparent PNG |
| `squished_assets/parts/`, `fullres/` | Cut-out character parts and the full-size Gemini character sheets |
| `squished_assets/previews/` | The first Gemini previews of the character sheets |
| `squished_assets/*.gif`, `*.png` | Overview pictures: lineup, all poses, everyone walking, ants eating fruits |

## The archive

`archive/` holds everything from Squished Battler that is not a character, in the same folder layout as before:
the old rules (`CLAUDE_old_game.md`, `README_old_game.md`), all maps, boxes, bushes and grass, the death
splashes, the fruit-bits and HUD previews, the Python tools that built the art and maps, and the Godot battle
test (it no longer runs from there, because its paths point at the old places). Only use something from the
archive when Artem asks for it.
