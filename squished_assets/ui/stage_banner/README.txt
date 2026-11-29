Stage HUD (top of the battle screen): one slim, short straight line, Artem's pick (Gemini art).

  Kitchen 1-8  o-o-o-o-o-o-o-O-o-o flag

On the left: the map's name and floor-wave, "Kitchen 1-8" = floor 1, wave 8. The text is drawn in code with Lilita One
(fonts/lilita-one-latin-400-normal.woff), name in warm yellow (#FFD45E), floor-wave in white, both with the game's dark
outline (#1A1A1A). It is right-aligned against the line, so the line never moves when the numbers change.
Then a thin bar with 10 wave dots and a little flag at the end:
  cleared waves  gemini/line/node_filled.png (red)
  current wave   gemini/line/node_current.png (1.5x bigger, with its glow; it gently pulses)
  waves to come  gemini/line/node_empty.png
  the bar        gemini/line/bar.png (stretch the middle, keep 16 px ends); its inside turns red up to the current dot
  the flag       gemini/line/flag.png (its pole is at x 3, bottom y 68)
Clearing a wave: that dot fills with a pop (1.4x back to 1x) and a hit-spark burst, the red runs on to the next dot
over 7 frames and that dot starts to glow; the numbers pop. Clearing wave 10: the last dot fills, the red runs to the
flag, the flag flaps, then the dots empty one by one from left to right and dot 1 glows; the floor number goes up.
10 waves per floor; floors never end. It is used on every map: only the name changes.
Sizes (art pixels): dots 44 px apart, filled dots about 37 px, the current one about 56 px, bar 22 px tall, flag
46 px. Artem found the first line too long, so it is short now: the line is about as long as the text. Text: 66 px
in art pixels; on screen the font is 3.2% of the screen width (about 35 px on a 1080 px wide phone), and the whole
thing is then about 45% of the screen width.
stage_line_states.png shows 1-1, 1-8, a dot filling, the last dot filling, the flag, and the next floor's start.
gemini/ has Gemini's sheets: the line (gemini_stage_line_v1.png) and the earlier ideas that were not picked.
Made by scripts/stage_hud.py (LineHUD: set(floor, wave, frame) every frame, then draw(picture, frame)).
