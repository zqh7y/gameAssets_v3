Squished Battler - the main screen UI (Nov 29 2026)

The game's main screen, laid out like Legend of Slime (Artem's ask): the fight on top, upgrades at the bottom.
Portrait 1080 x 1920. main_screen_mockup.png shows how it should look; layout.json has the x, y, width, height of
every piece in it (px on the 1080 x 1920 screen). All UI art is from Gemini (gemini/ has the 4 full sheets) in the
game's style; nothing in it has text: all text is drawn in code with Lilita One
(squished_assets/ui/stage_banner/fonts/lilita-one-latin-400-normal.woff).
Made by scripts/main_screen_mockup.py.

SCREEN, TOP TO BOTTOM
  0-1000     the fight: the kitchen (squished_assets/battle_area/kitchen, its README tells how it moves) scaled by
             1.302 to fill 1000 px of height, its left side shown (picture x 0..829). Fighters stand on y 870.
             The cherry stands at x 249 and shoots to the right; the enemies come in from the right edge.
             Over the fight:
               top bar (y 30-126): power, coins, sugar cubes (dark pills with their icon over the left end) and the
                 menu button on the right
               the stage line under it (y 154): squished_assets/ui/stage_banner/README.txt
               the quest note on the right (y 250-518) with the red alert badge on its corner
               the side tab on the right edge (y 560)
               the skill row at the bottom of the fight (y 872-984): 6 slots and the round AUTO button
  1000-1745  the upgrades: the wooden board (from y 986 to the bottom) holding the upgrade cards, 156 px tall with
             12 px between them, starting at y 1036; the list scrolls (the 5th card peeks out under the tab bar)
  1745-1920  the tab bar: 6 tabs on a dark wood strip (#5C3A22)

PIECES (sizes are the art's own pixels)
  panels/bottom_panel_board.png  1236 x 283  9-slice, 70 px corners
  panels/upgrade_card.png         687 x 178  scale to the card's height, then stretch only the middle:
                                             keep 170 px on the left (the round icon spot is there, centre x 85,
                                             y 76) and 50 px on the right
  panels/pill_dark.png            475 x 105  scale to the height, keep 55 px at each end, stretch the middle
  panels/quest_note.png           167 x 179  just scale it (250 px wide on screen)
  buttons/button_green.png        240 x 159  Upgrade button: scale to the height, keep 60 px ends, stretch the middle
  buttons/button_grey.png         239 x 159  the same button when you can't pay
  buttons/button_menu.png         146 x 136
  buttons/skill_slot_empty.png, skill_slot_locked.png, skill_slot_add.png   228 x 224 (112 px on screen)
  buttons/button_auto.png         207 x 216  the round gear button ("AUTO" written over its bottom edge)
  buttons/side_tab.png            259 x 144  its right side sits on the screen's right edge
  tabs/tab_normal.png, tabs/tab_selected.png   9-slice, 40 px corners; the selected tab is 24 px taller
  tabs/tab_icon_hero, weapons, friends, skills, areas, shop .png
  icons/coin.png (coins), sugar_cube.png (sugar cubes, the rare money), power.png (power score), alert_badge.png,
        padlock.png, stat_damage, stat_hp, stat_hp_regen, stat_fire_rate, stat_crit_chance, stat_crit_damage .png

TEXT (Lilita One; "outlined" = dark #1A1A1A outline, 4 px)
  top bar numbers        42 px, white, outlined, centred in the pill right of the icon
  upgrade card: name     34 px, brown #7A4A2A          value 50 px, dark brown #4A2E1A
                level    30 px, white, outlined, under the icon ("Lv 44")
  Upgrade button         "Upgrade" 34 px and the price 34 px next to a small coin, white, outlined
  quest note             title 34 px brown, task 30 px dark brown, progress 34 px green #408C3C, reward 34 px
  AUTO                   30 px, white, outlined
  tab labels             30 px, dark brown (Hero, Guns, Friends, Skills, Areas, Shop)
  big numbers are short: 1.2K, 3.4M, 5.6B

HOW IT BEHAVES (suggested, Artem can change it)
  - Popping an enemy gives coins (a few coins fly to the coin counter). Each upgrade costs coins; the price goes up
    every level. The button is green when you can pay and grey when you can't; it squashes a little when pressed.
  - Upgrades: Damage, Health, Health Regen (% of health per second), Fire Rate (shots per second), Crit Chance,
    Crit Damage. Power (top left) is one number made from all of them.
  - Sugar cubes are the rare money; quests give them. The quest note shows the task and its progress; when it is
    done the alert badge shows and a tap collects the reward, then the next quest comes.
  - Only the Hero tab works for now; the other tabs and 5 of the 6 skill slots are locked (padlock): a tap shows a
    small "Coming soon". AUTO toggles on and off. The side tab and the menu button can open nothing yet.

UNIT SIZES ON THIS SCREEN (multiply the art by these; the same for walk, shoot, bite and death strips)
  cherry 0.755   small ant 0.444 and fast ant 0.376 (ants at half size, as Artem asked)   mouse 0.547
  butterfly 0.619   (= the unit table's scale x 3.417; ants x 1.709)
  death splashes lie flat on the counter: turn to a random angle, then squash to 50% height.
