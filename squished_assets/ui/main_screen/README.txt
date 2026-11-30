Squished Battler - the main screen UI (v2, Nov 29 2026)

The game's main screen, laid out like Legend of Slime (Artem's ask): the fight on top, upgrades at the bottom.
Portrait 1080 x 1920. main_screen_mockup.png shows how it should look; layout.json has the x, y, width, height of
every piece in it (px on the 1080 x 1920 screen) and the unit sizes. All UI art is from Gemini (gemini/ has the 11
full sheets) in the game's style; nothing in it has text: all text is drawn in code with Lilita One
(squished_assets/ui/stage_banner/fonts/lilita-one-latin-400-normal.woff).
Made by scripts/main_screen_mockup.py.

v2 changes (Artem): the money is seeds now (ants carry seeds), with a flat seed icon, and a new sugar cube icon; the upgrade section restyled flat like the icons (thick dark outlines, flat colours:
gemini/sheet8; the painted board, card and buttons are in unused/ui/main_screen_painted_panel/); no tab bar; a wider fight (the whole kitchen, so the cherry and the enemies are about twice as
far apart); the skill slots on their own one-colour band; only seeds (with what they earn per second) and
sugar cubes at the top, smaller; no quest note, side tab, power or menu button; new upgrade icons with no circle
behind them, on a plain card, drawn flat like Artem's reference (gemini/sheet7). The dropped pieces are in
squished_assets/unused/ui/main_screen_first_try/ (the glossy icons that came between: unused/ui/main_screen_glossy_icons/).

Later on Nov 29 (Artem): the DPS box between the seeds and the sugar cubes (Artem picked the place out of 3); the AUTO
button deleted ("its useless"; its art is in unused/ui/main_screen/); no health bars over enemies; the fight's edges glow
red when the cherry's health is low; the juice splashes fade away every new wave; every enemy keeps one size.

Nov 30 (Artem: "do everything except the 7. use gemini tho."; all new art from Gemini):
  - every enemy is an ant: small, fast, fire (groups of 3), wasp ant (flies, stings), butterfly ant (flies high); wave 10
    of every floor has one of 6 mutant ant bosses (squished_assets/enemies/boss/), which drops sugar cubes
  - the 6 skill slots work (squished_assets/ui/skills/README.txt), a fruit friend for every boss beaten (they stand on
    the back of the counter and shoot), a stronger gun for the cherry every 5 floors
  - sounds (made in code for now), kill streaks (the combo badge) and DOUBLE!/TRIPLE!, WAVE CLEAR! with bonus seeds,
    PERFECT! (x2 when nothing touched the cherry), slow motion on a wave's last kill, a milestone every 10 upgrade
    levels (gold flash and star), seeds earned while away (the moon popup)
  - later the same day (Artem: boss moves, cooler alerts, a better combo, a dramatic boss wave, a better boss bar): the
    bosses move with Gemini's poses (hands, head, roar), the WARNING before a boss, the dark kitchen, stomps, the new
    boss bar with the boss's face, the combo badge, the winged banner: squished_assets/ui/drama/README.txt
  The mockup shows the fight's layout (it now has a butterfly ant and a fire ant); the play test shows all of it moving.

SCREEN, TOP TO BOTTOM
  0-558      the fight: the whole kitchen (squished_assets/battle_area/kitchen, its README tells how it moves)
             scaled 0.785 (= 1080 / 1376) to fit the width, cut at y 558, just under the counter top.
             Fighters stand on y 524. The cherry stands at x 150 and shoots to the right; the enemies come in from
             the right edge. Over the fight:
               top bar (y 20-80): seeds on the left, sugar cubes on the right (dark pills with their icon over the
                 left end); seeds show what they earn per second after the number: "973 - 12/sec"; between them
                 the DPS box (a 300 px dark pill, x 465-765): the cherry's DPS / the DPS this wave needs, "DPS 62 / 85"
               the stage line under it (y 100): squished_assets/ui/stage_banner/README.txt
  558-698    the skill band: one colour, warm brown #7A4E2C, with a 5 px dark line (#1A1A1A) along its top and a
             4 px lighter line (#96663E) under that. On it: 6 skill slots (100 px, 12 px apart, from x 24, y 574).
             No AUTO button (Artem deleted it)
  692-1920   the upgrades: the wooden tray (9-slice, its bottom edge at the bottom of the screen; its top 6 px are
             under the skill band) holding 6 upgrade cards, 948 x 168 px at x 66, the first at y 758, 17.6 px
             apart (spread evenly, 66 px from the tray's top and bottom). No tab bar: the space is the board's.
             On a taller phone the cards keep their size and the board just gets taller.

PIECES (sizes are the art's own pixels)
  panels/bottom_panel_board.png  1234 x 275  the wooden tray: 9-slice with 100 px corners (of the art), drawn at
                                             0.85 (85 px corners on screen); its inside is flat, so it stretches
  panels/upgrade_card.png        1232 x 200  the card: scale to the card's height, keep 70 px (of the art) at each
                                             end, stretch the middle
  panels/pill_dark.png            475 x 105  scale to the height, keep 55 px at each end, stretch the middle
  buttons/button_green.png        347 x 153  Upgrade button, 252 x 118 on screen: scale to the height, keep 60 px
                                             ends, stretch the middle; the green face is its top 77%, a darker lip
                                             under it
  buttons/button_grey.png         348 x 153  the same button when you can't pay
  buttons/skill_slot_empty.png, skill_slot_locked.png, skill_slot_add.png   228 x 224 (100 px on screen)
  icons/seed.png (seeds, the money: a seed with a little green sprout, seed 13 of gemini/sheet11; all 25 seeds are in
        unused/ui/money_icon_options/seeds/, the leaf one Artem also liked is seed_14), sugar_cube.png (sugar cubes, the gems,
        the rare money: a pink sugar crystal, gemini/sheet9); flat like the rest (the other options are in
        unused/ui/money_icon_options/, the painted ones in unused/ui/main_screen_painted_money/)
  icons/stat_damage, stat_hp, stat_hp_regen, stat_fire_rate, stat_crit_chance, stat_crit_damage .png
        the upgrade icons, flat sticker style (thick dark outline, flat colours, one small highlight), no circle
        behind them; each fitted into a 124 x 104 box on the card, centred at x 158
        and 71 px below the card's top

TEXT (Lilita One; "outlined" = dark #1A1A1A outline, 4 px)
  top bar                seeds 34 px white, outlined, then " - 12/sec" 26 px pale yellow #FFE6A0, outlined, both
                         centred together in the pill right of the seed; sugar cubes 34 px white, outlined
  DPS box                "DPS " 26 px pale yellow #FFE6A0, your DPS 34 px white (light red #FF6B5E while it is below
                         what the wave needs), " / 85" 26 px pale yellow; all outlined, centred together in the pill.
                         When your DPS goes up the number pops (1.3x, back in a third of a second)
  upgrade card: name     34 px, brown #7A4A2A, left edge at x 252, 55 px below the card's top
                value    50 px, dark brown #4A2E1A, 102 px below the card's top
                level    28 px, white, outlined, under the icon ("Lv 44"), 128 px below the card's top
                a thin line (#DEC8A2, 5 px) at x 234 between the icon and the words
                the button: 26 px in from the card's right end, centred at 48% of the card's height
  Upgrade button         "Upgrade" 33 px at 28% of the button's height, and the price 33 px next to a small seed
                         (44 px) at 58%, white, outlined (both on the green face, above the lip)
  big numbers are short: 1.2K, 3.4M, 5.6B

HOW IT BEHAVES (suggested, Artem can change it)
  - Popping an enemy gives seeds (a few seeds fly to the seed counter). "N/sec" after the seeds is how many seeds
    came in per second over the last 10 seconds (updated every second).
  - Each upgrade costs seeds; the price goes up every level. The button is green when you can pay and grey when you
    can't; it squashes a little when pressed.
  - Upgrades: Damage, Health, Health Regen (% of health per second), Fire Rate (shots per second), Crit Chance,
    Crit Damage.
  - Sugar cubes are the rare money. The quest note that gave them is gone, so nothing gives them yet (Artem decides).
  - 5 of the 6 skill slots are locked (padlock) and the "+" slot does nothing yet: a tap shows a small
    "Coming soon".
  - The DPS box. Your DPS = damage x fire rate x (1 + crit chance x (crit damage - 1)): the average, crits counted in.
    The wave's DPS is worked out when the wave starts: enough to kill every enemy of the wave between coming into range
    (700 px from the cherry) and reaching it, over the hardest stretch of the wave, counting whole shots (at 5 a
    second), times 1.1. In a simulation, at exactly that DPS about 8 waves in 10 end with no enemy reaching the cherry;
    at 80% of it about 1 in 10. The play test's recommendedDps() is the reference. Tapping the box says what it shows.
  - No health bars over enemies (Artem). The cherry keeps its small bar.
  - Low health: under 35% of the cherry's health the fight's edges glow red (rgba 200,30,48), strongest on the left and
    right (300 px in), lighter at the top and bottom (120 px), pulsing faster the lower it gets; it fades in and out.
  - Every new wave the last wave's juice splashes fade away in 0.5 s, so each wave starts on a clean floor (Artem).

UNIT SIZES ON THIS SCREEN (multiply the art by these; the same for walk, shoot, bite and death strips)
  cherry 0.455   small ant 0.268 and fast ant 0.227 (ants at half size, as Artem asked)
  (= the unit table's scale x 2.060; ants x 1.030). The mouse was dropped (Nov 29), the butterfly on Nov 30.
  Nov 30: fire ant 0.3085, wasp ant 0.3117, butterfly ant 0.3509 (anim_export/ant_enemies/ant_enemies.json "on_screen");
  the bosses about 0.59-0.62 (anim_export/bosses/bosses.json "on_screen", 160-175 px tall on screen).
  Every enemy is always its own size: no road, mutation or split makes it bigger or smaller (Artem).
  death splashes lie flat on the counter: turn to a random angle, then squash to 50% height; they fade away when the
  next wave starts.
