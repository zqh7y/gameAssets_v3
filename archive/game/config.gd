class_name Config
## Every gameplay number of the battle test lives here: change a number, save, press Play.
## Speeds are in map tiles per second (1 tile = 59.55 px on the 1072 x 1907 map).
## Numbers marked "guess" are first guesses for testing, not decided rules. Tune them freely.

# ---------------------------------------------------------------- round (from the rules)
const ROUND_TIME := 40.0          # seconds; the round also ends when every fruit is eaten or has escaped
const ESCAPE_TO_WIN := 0.10       # fruits win if this share of them escapes off the top edge

# ---------------------------------------------------------------- test armies (no draft yet)
# Grapes come in bunches: "grape": 2 means 2 bunches of GRAPES_PER_BUNCH grapes.
const FRUIT_ARMY := {"grape": 2, "cherry": 2, "malina": 2, "tomato": 2, "potato": 2, "avocado": 2}
const ANT_ARMY := {"ant_small": 7, "ant_fast": 2, "ant_strong": 2, "ant_queen": 1}
const GRAPES_PER_BUNCH := 5

# ---------------------------------------------------------------- units
# scale: art size -> map size (from CLAUDE.md, worked out from the drawn bodies; don't change)
# speed: tiles per second (guess)
# hp:    how much eating a fruit takes; 1.0 = one grape (guess, except cherry = about 2x a grape)
const FRUITS := {
	"grape":   {"scale": 0.200, "speed": 2.4, "hp": 1.0},
	"cherry":  {"scale": 0.221, "speed": 1.5, "hp": 2.0},
	"malina":  {"scale": 0.238, "speed": 1.7, "hp": 1.3},
	"tomato":  {"scale": 0.221, "speed": 1.6, "hp": 1.5},
	"potato":  {"scale": 0.202, "speed": 1.4, "hp": 1.6},
	"avocado": {"scale": 0.217, "speed": 1.4, "hp": 1.6},
}

# eat: how fast the ant eats; 1.0 eats one grape in one play of the eaten animation (2.7 s) (guess)
# walk_fps: from the animation README
const ANTS := {
	"ant_small":  {"scale": 0.260, "speed": 1.9, "eat": 1.0, "walk_fps": 12.0},
	"ant_fast":   {"scale": 0.220, "speed": 2.9, "eat": 0.8, "walk_fps": 18.0},
	"ant_strong": {"scale": 0.182, "speed": 1.5, "eat": 1.6, "walk_fps": 8.0},
	"ant_queen":  {"scale": 0.168, "speed": 1.0, "eat": 1.2, "walk_fps": 6.0},
}

# ---------------------------------------------------------------- animation (from the animation README)
const FRUIT_WALK_FPS := 10.0
const BITE_FPS := 12.0            # ant bite loop and fruit eaten strip play together at this speed
const SPLASH_FRAME := 29          # eaten frame where the death splash starts
const SPLASH_FPS := 24.0
const SPLASH_SCALE_MIN := 0.9
const SPLASH_SCALE_MAX := 1.1

# ---------------------------------------------------------------- map rules
const HOLE_TRAVEL_TIME := 1.0     # seconds inside an ant hole before popping out of its partner
const HOLE_COOLDOWN := 3.0        # seconds before a hole pair can be used again (suggested, untested)
const HIDDEN_FRUIT_ALPHA := 0.55  # test-only look for a fruit hidden in a bush (until bushes are sprites)

# ---------------------------------------------------------------- ant brain (guess)
const ANT_THINK_TIME := 0.3       # seconds between target / route updates
const CATCH_RANGE := 0.75         # tiles: an ant this close to a visible fruit grabs it
const ANT_SPREAD := 2.5           # extra tiles of "distance" per other ant already chasing a fruit
const ANT_KEEP_TARGET := 1.5      # tiles of bonus for the fruit an ant is already chasing

# ---------------------------------------------------------------- crowding (look only; units walk through each other)
const SPREAD_RADIUS := 0.55       # tiles
const SPREAD_PUSH := 1.2          # tiles per second at full overlap
